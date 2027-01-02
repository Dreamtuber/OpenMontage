"""Flag unexpected image jumps in a constant-frame-rate animation export."""

import argparse
import json
import math
from pathlib import Path


def inspect_video(path: Path, frames: int, cuts: set[int], threshold: float) -> dict:
    import cv2

    if frames < 1 or any(not 0 < cut < frames for cut in cuts):
        raise ValueError("Use zero-based cut indices between 1 and frames - 1")
    if not 0 < threshold <= 255:
        raise ValueError("Threshold must be in (0, 255]")
    video = cv2.VideoCapture(str(path))
    jumps = []
    previous = None
    count = 0
    try:
        fps = video.get(cv2.CAP_PROP_FPS)
        if not video.isOpened() or not math.isfinite(fps) or fps <= 0:
            raise ValueError(f"Cannot read video or frame rate from {path}")
        while True:
            ok, frame = video.read()
            if not ok:
                break
            sample = cv2.resize(frame, (192, 108), interpolation=cv2.INTER_AREA)
            if previous is not None and count not in cuts:
                change = cv2.absdiff(sample, previous).mean()
                if change > threshold:
                    jumps.append(
                        {
                            "frame": count,
                            "seconds": count / fps,
                            "change": round(float(change), 2),
                        }
                    )
            count += 1
            previous = sample
    finally:
        video.release()
    return {"decoded": count, "expected": frames, "unexpected_changes": jumps}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--frames", type=int, required=True)
    parser.add_argument(
        "--cuts",
        type=int,
        nargs="*",
        default=[],
        help="Zero-based first frames after cuts",
    )
    parser.add_argument("--threshold", type=float, default=36.0)
    args = parser.parse_args()
    try:
        report = inspect_video(args.video, args.frames, set(args.cuts), args.threshold)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    return int(report["decoded"] != args.frames or bool(report["unexpected_changes"]))


if __name__ == "__main__":
    raise SystemExit(main())
