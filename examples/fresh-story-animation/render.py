"""Render a deterministic, externally authored Skia story module.

No credentials or media are included. Supply the approved audio separately.
"""
from __future__ import annotations

import argparse
import ast
import concurrent.futures
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import time

import numpy as np
from PIL import Image, ImageDraw

ALLOWED_IMPORTS = {'math', 'functools', 'numpy', 'skia'}


def inspect_source(path: Path) -> dict:
    """Audit guard, not a security sandbox. Review source before executing it."""
    source = path.read_text()
    tree = ast.parse(source, str(path))
    compile(tree, str(path), 'exec')
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split('.')[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imports.add((node.module or '').split('.')[0])
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in {'eval', 'exec', 'open', '__import__', 'compile'}:
                raise ValueError(f'Forbidden call: {node.func.id}')
    if imports - ALLOWED_IMPORTS:
        raise ValueError(f'Unexpected imports: {imports - ALLOWED_IMPORTS}')
    return {'sha256': hashlib.sha256(source.encode()).hexdigest(), 'imports': sorted(imports),
            'lines': len(source.splitlines()), 'note': 'Static audit guard only; human review is still required.'}


def load(path: str):
    spec = importlib.util.spec_from_file_location('fresh_film', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def validate(module, output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    shots = module.SHOTS
    assert abs(shots[0]['start']) < 1e-6
    assert abs(shots[-1]['end'] - 120) < 1e-6
    for a, b in zip(shots, shots[1:]):
        assert abs(a['end'] - b['start']) < 1e-6, (a, b)
    samples = []
    started = time.monotonic()
    for i, shot in enumerate(shots):
        assert shot['end'] > shot['start']
        t = (shot['start'] + shot['end']) / 2
        frame = module.render_frame(t)
        assert frame.shape == (720, 1280, 3), frame.shape
        assert frame.dtype == np.uint8
        assert frame.std() > 8, (i, 'blank or near blank')
        path = output / f'shot-{i+1:02d}.png'
        Image.fromarray(frame).save(path)
        delta = np.abs(frame.astype(float) - module.render_frame(min(t+0.25,shot['end']-0.01)).astype(float)).mean()
        samples.append({'shot': i+1, 'time': t, 'title': shot['title'], 'frame': str(path), 'motion_mean_absolute_delta': round(float(delta), 3)})
        # Exercise both sides of each cut to catch edge-only failures.
        for edge in (shot['start']+0.001, shot['end']-0.001):
            boundary = module.render_frame(edge, 640, 360)
            assert boundary.shape == (360, 640, 3)
    report = {'shots': samples, 'validation_seconds': round(time.monotonic()-started, 2)}
    (output/'validation.json').write_text(json.dumps(report, indent=2))
    for page in range(math.ceil(len(samples)/8)):
        sheet = Image.new('RGB', (1280, 4*390), '#eef0eb')
        d = ImageDraw.Draw(sheet)
        for j,s in enumerate(samples[page*8:page*8+8]):
            x,y=(j%2)*640,(j//2)*390
            with Image.open(s['frame']) as image:
                sheet.paste(image.resize((640,360)),(x,y))
            d.text((x+10,y+366),f"{s['shot']:02d} | {s['time']:.2f}s | {s['title']}",fill='#172a30')
        sheet.save(output/f'contact-{page+1:02d}.jpg',quality=94)
    return report


def render_segment(source: str, directory: str, start: float, end: float, fps: int) -> str:
    module = load(source)
    path = Path(directory)/f'segment-{int(start):03d}.mp4'
    log = path.with_suffix('.log')
    command = ['ffmpeg','-y','-v','warning','-f','rawvideo','-pix_fmt','rgb24',
               '-s','1280x720','-r',str(fps),'-i','pipe:0','-an','-c:v','libx264',
               '-preset','fast','-crf','18','-pix_fmt','yuv420p','-threads','2',str(path)]
    with log.open('w') as errors:
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=errors)
        try:
            for frame in range(round(start*fps),round(end*fps)):
                process.stdin.write(module.render_frame(frame/fps).tobytes())
                if frame % (fps*2) == 0:
                    path.with_suffix('.progress.json').write_text(json.dumps({'frame':frame,'end_frame':round(end*fps)}))
            process.stdin.close()
            if process.wait() != 0:
                raise RuntimeError(f'FFmpeg failed, see {log}')
        except BaseException:
            process.kill()
            process.wait()
            raise
    path.with_suffix('.progress.json').write_text(json.dumps({'frame':round(end*fps),'end_frame':round(end*fps),'status':'completed'}))
    return str(path)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,default=Path(__file__).with_name('film.py'))
    p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--audio',type=Path)
    p.add_argument('--subtitles',type=Path)
    p.add_argument('--validate-only',action='store_true')
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--fps',type=int,default=60)
    a=p.parse_args()
    if a.fps < 1 or a.workers < 1:
        p.error("--fps and --workers must be positive integers")
    a.output_dir.mkdir(parents=True,exist_ok=True)
    audit=inspect_source(a.source)
    (a.output_dir/'source-audit.json').write_text(json.dumps(audit,indent=2))
    print(json.dumps(audit),flush=True)
    module=load(str(a.source.resolve()))
    report=validate(module,a.output_dir/'snapshots')
    print(f"Validated {len(report['shots'])} shots",flush=True)
    if a.validate_only:return
    if not a.audio or not a.audio.is_file():p.error('--audio must point to a provided audio track')
    started=time.monotonic()
    segments=a.output_dir/'segments';segments.mkdir(exist_ok=True)
    with concurrent.futures.ProcessPoolExecutor(max_workers=a.workers) as pool:
        futures=[pool.submit(render_segment,str(a.source.resolve()),str(segments.resolve()),i,i+15,a.fps) for i in range(0,120,15)]
        for future in concurrent.futures.as_completed(futures):
            print('Completed '+future.result(),flush=True)
    listing=segments/'concat.txt'
    listing.write_text(''.join(f"file 'segment-{i:03d}.mp4'\n" for i in range(0,120,15)))
    output=a.output_dir/'The-Torn-Shoe-120s-v14.mp4'
    cmd=['ffmpeg','-y','-v','warning','-f','concat','-safe','0','-i',str(listing),'-i',str(a.audio)]
    if a.subtitles:cmd+=['-i',str(a.subtitles)]
    cmd+=['-map','0:v:0','-map','1:a:0']
    if a.subtitles:cmd+=['-map','2:s:0','-c:s','mov_text','-metadata:s:s:0','language=eng']
    cmd+=['-c:v','copy','-c:a','copy','-t','120','-movflags','+faststart',str(output)]
    subprocess.run(cmd,check=True)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(output)]))
    result={'render_seconds':round(time.monotonic()-started,2),'output':str(output),'source_audit':audit,'probe':probe}
    (a.output_dir/'technical-report.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({'output':str(output),'render_seconds':result['render_seconds']}),flush=True)


if __name__=='__main__':
    main()
