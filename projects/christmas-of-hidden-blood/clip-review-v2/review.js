const summary = document.querySelector('#summary');
const globalNav = document.querySelector('#global-nav');
const nav = document.querySelector('#clips');
const main = document.querySelector('#main');
const liveStatus = document.querySelector('#live-status');
const checkpointURL = new URL('../artifacts/chapter-01-v2/checkpoint.json', location.href);
const projectURL = new URL('../', location.href);
const STORAGE_KEY = 'om_ref_picks_christmas_ch01_v2';
const MAX_IMAGES = 10;
const MAX_VIDEOS = 5;
const MAX_AUDIOS = 5;

const tabs = [
  ['refs', 'Node & Reference'],
  ['script', 'Kịch bản'],
  ['storyboard', 'Storyboard'],
  ['blocking', 'Blocking'],
  ['previs', 'Blender previs'],
];

const CATEGORIES = [
  ['all', 'Tất cả'],
  ['character', 'Nhân vật (Height)'],
  ['prop', 'Đạo cụ (Size)'],
  ['location', 'Bối cảnh'],
  ['previs', 'Hình học & Previs'],
  ['audio', 'Âm thanh / Giọng (@Audio)'],
];

const CATEGORY_COLORS = {
  character: '#b0dad8',
  prop: '#f0cb92',
  location: '#8ed1a4',
  previs: '#c9a8f0',
  audio: '#f2a7c3',
};

const SCENE_TITLES = {
  'C01-S01': 'Tiệm bánh cuối ca',
  'C01-S02': 'Phố Mill Street',
  'C01-S03': 'Trạm xe buýt',
};

const PROP_SIZES = {
  'P-C1': 'Size: áo khoác nữ size M · dài ~74 cm',
  'P-C2': 'Size: áo khoác mở rộng vai ~55 × 74 cm',
  'L-T1': 'Size: cận bàn tay · băng dán ~7 × 2 cm',
  'L-T2': 'Size: cận bàn tay · băng mới ~7 × 2 cm',
};

const escape = value => String(value ?? '').replace(/[&<>"']/g, ch =>
  ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'})[ch]);
const path = value => escape(new URL(value, projectURL).href);
const formatTime = sec => String(Math.floor(sec / 60)).padStart(2, '0') + ':' + String(sec % 60).padStart(2, '0');
const formatCueTime = sec => formatTime(Math.floor(sec)) + '.' + (sec % 1).toFixed(1).slice(2);
const speakerLabel = speaker => ({
  'Nora (off-screen phone audio)': 'Nora · mẹ Lily, qua điện thoại',
  'Lily (off-screen)': 'Lily · ngoài hình',
})[speaker] ?? speaker;

function announce(msg) {
  if (liveStatus) liveStatus.textContent = msg;
}

function loadOverrides() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}');
  } catch {
    return {};
  }
}

function saveOverrides(overrides) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(overrides));
  } catch {
    // ignore storage quota errors
  }
}

try {
  const response = await fetch(checkpointURL, { cache: 'no-store' });
  if (!response.ok) throw Error(response.status);
  const data = await response.json();

  const requestedTab = new URLSearchParams(location.search).get('view');
  let tab = tabs.some(([key]) => key === requestedTab) ? requestedTab : 'refs';
  let activeCategory = 'all';
  let libraryCategory = 'all';
  let poolQuery = '';
  let userOverrides = loadOverrides();
  let copyNotice = '';
  let lastExportCmd = '';
  let selectedNode = { type: 'clip', id: 'stop-02' };
  let wireFocusOnly = false;
  let graphZoom = 1;
  let wireObserver = null;

  // Build unified AI Reference Catalog from character_plan.assets + data.refs + audio_refs
  const samplesByAssetId = Object.fromEntries(
    (data.character_plan?.sample_review?.samples ?? []).map(sample => [sample.asset_id, sample])
  );

  const catalog = [];
  const catalogById = {};

  const addCatalogItem = item => {
    if (catalogById[item.id]) return;
    catalog.push(item);
    catalogById[item.id] = item;
  };

  // 1. Characters & Props
  for (const [id, asset] of Object.entries(data.character_plan?.assets ?? {})) {
    const sample = samplesByAssetId[id];
    const character = data.character_plan?.characters?.[asset.character];
    const isProp = asset.role === 'prop_state' || id.startsWith('P-');
    const category = isProp ? 'prop' : 'character';
    const metric = isProp
      ? (PROP_SIZES[id] ?? 'Size: đạo cụ theo tỉ lệ thật')
      : (id.startsWith('L-T') ? (PROP_SIZES[id] ?? 'Size: cận bàn tay') : (character ? `Height: ${character.height_cm} cm` : ''));
    addCatalogItem({
      id,
      label: asset.label,
      category,
      kind: 'image',
      role: isProp ? 'Đạo cụ' : (asset.layout === 'body_left_face_right' ? 'Character sheet 3:2' : 'Cận chi tiết'),
      status: asset.status,
      metric,
      path: sample?.path ?? null,
      promptPath: sample?.prompt_path ?? null,
      parentId: asset.parent_asset_id ?? asset.source_asset_id ?? null,
      note: sample?.review_summary ?? asset.change ?? asset.preserve ?? 'Asset nhân vật/đạo cụ trong kế hoạch.',
    });
  }

  // 2. Locations, Geometry, Motion & Audio from data.refs
  for (const [id, ref] of Object.entries(data.refs ?? {})) {
    const isAudio = ref.kind === 'audio' || ref.role === 'audio' || ref.role === 'voice';
    const category = isAudio ? 'audio' : (ref.role === 'location' ? 'location' : 'previs');
    const roleLabel = isAudio ? 'Audio / Giọng mẫu'
      : ref.role === 'location' ? 'Bối cảnh'
      : ref.role === 'geometry' ? 'Hình học Blender'
      : ref.role === 'motion' ? 'Video chuyển động' : ref.role;
    addCatalogItem({
      id,
      label: ref.label,
      category,
      kind: isAudio ? 'audio' : ref.kind,
      role: roleLabel,
      status: 'ready',
      metric: isAudio ? 'Audio ref · @Audio' : (ref.kind === 'video' ? 'Video previs · 12 fps' : (ref.role === 'location' ? 'Location ref' : 'Geometry ref')),
      path: ref.path,
      promptPath: null,
      parentId: null,
      note: ref.note,
    });
  }

  // 3. Explicit audio_refs or Chapter 1 existing audio stems for @Audio1..5 conditioning
  const audioRefs = data.audio_refs ?? [
    {
      id: 'A-VOICE-01',
      label: 'Thoại nháp tiếng Anh Mỹ (en-US)',
      kind: 'audio',
      role: 'Voice / Accent ref',
      status: 'ready',
      metric: 'Audio · FLAC · General American',
      path: 'assets/audio/chapter-01/thoai-nhap-en-us.flac',
      note: 'Tham chiếu nhịp thoại và giọng tiếng Anh Mỹ cho các cảnh có đối thoại (tùy chọn gắn @Audio).',
    },
    {
      id: 'A-AMB-01',
      label: 'Ambience & Foley đêm mùa đông',
      kind: 'audio',
      role: 'Ambience / SFX ref',
      status: 'ready',
      metric: 'Audio · FLAC · Foley nháp',
      path: 'assets/audio/chapter-01/ambience-foley-nhap.flac',
      note: 'Tiếng gió đêm, quạt lò và bước chân nền cho các cảnh chuyển ngoài phố.',
    },
    {
      id: 'A-PACE-01',
      label: 'Bản nghe nhịp tổng Chapter 1 (3:10)',
      kind: 'audio',
      role: 'Pacing ref',
      status: 'ready',
      metric: 'Audio · MP3 · 03:10',
      path: 'assets/audio/chapter-01/nghe-nhip-chapter-01.mp3',
      note: 'Bản mix nhịp toàn chương dùng tham chiếu tiết tấu khi cần.',
    },
  ];
  for (const aud of audioRefs) {
    addCatalogItem({
      id: aud.id,
      label: aud.label,
      category: 'audio',
      kind: 'audio',
      role: aud.role ?? 'Audio / Giọng mẫu',
      status: aud.status ?? 'ready',
      metric: aud.metric ?? 'Audio ref',
      path: aud.path ?? null,
      promptPath: null,
      parentId: null,
      note: aud.note ?? 'Tham chiếu âm thanh / giọng nói cho Seedance 2.5 Flash (@Audio1..5).',
    });
  }

  // Compute Agent's default recommended picks per clip
  // IMPORTANT: preserve clip.inputs FIRST so @Image1..N / @Video1 match clip.prompt!
  function getAgentDefaults(clip) {
    if (Array.isArray(clip.selected_references) && clip.selected_references.length) {
      return clip.selected_references.map(r => r.asset_id).filter(id => Boolean(catalogById[id]));
    }
    const ordered = [];
    const seen = new Set();
    const push = id => {
      if (id && catalogById[id] && !seen.has(id)) {
        seen.add(id);
        ordered.push(id);
      }
    };
    for (const input of (clip.inputs ?? [])) push(input.asset_id);
    for (const id of (clip.pending_character_refs ?? [])) push(id);
    return ordered;
  }

  function getActivePicks(clip) {
    if (Array.isArray(userOverrides[clip.id])) {
      return userOverrides[clip.id].filter(id => Boolean(catalogById[id]));
    }
    return getAgentDefaults(clip);
  }

  function isModified(clip) {
    if (!Array.isArray(userOverrides[clip.id])) return false;
    const def = getAgentDefaults(clip);
    const cur = getActivePicks(clip);
    if (def.length !== cur.length) return true;
    return def.some((id, i) => cur[i] !== id);
  }

  function assignSlots(ids) {
    let imgIdx = 0;
    let vidIdx = 0;
    let audIdx = 0;
    return ids.map(id => {
      const item = catalogById[id];
      if (!item) return null;
      const slot = item.kind === 'video'
        ? `@Video${++vidIdx}`
        : item.kind === 'audio'
          ? `@Audio${++audIdx}`
          : `@Image${++imgIdx}`;
      return { slot, item };
    }).filter(Boolean);
  }

  function countKinds(assigned) {
    return {
      images: assigned.filter(s => s.item.kind !== 'video' && s.item.kind !== 'audio').length,
      videos: assigned.filter(s => s.item.kind === 'video').length,
      audios: assigned.filter(s => s.item.kind === 'audio').length,
    };
  }

  function getSlotDrift(clip) {
    const assigned = assignSlots(getActivePicks(clip));
    const currentById = Object.fromEntries(assigned.map(s => [s.item.id, s.slot]));
    const shifts = [];
    for (const inp of (clip.inputs ?? [])) {
      const now = currentById[inp.asset_id];
      if (now !== inp.slot) {
        shifts.push({
          asset_id: inp.asset_id,
          label: catalogById[inp.asset_id]?.label ?? inp.asset_id,
          old_slot: inp.slot,
          new_slot: now ?? 'đã gỡ',
        });
      }
    }
    return shifts;
  }

  function togglePick(clip, assetId) {
    const current = [...getActivePicks(clip)];
    const idx = current.indexOf(assetId);
    if (idx >= 0) {
      current.splice(idx, 1);
      copyNotice = '';
    } else {
      const item = catalogById[assetId];
      if (!item) return;
      const counts = countKinds(assignSlots(current));
      if (item.kind === 'video' && counts.videos >= MAX_VIDEOS) {
        copyNotice = `Đã đạt giới hạn tối đa ${MAX_VIDEOS} video ref cho ${clip.id}.`;
        announce(copyNotice);
        render();
        return;
      }
      if (item.kind === 'audio' && counts.audios >= MAX_AUDIOS) {
        copyNotice = `Đã đạt giới hạn tối đa ${MAX_AUDIOS} audio ref cho ${clip.id}.`;
        announce(copyNotice);
        render();
        return;
      }
      if (item.kind !== 'video' && item.kind !== 'audio' && counts.images >= MAX_IMAGES) {
        copyNotice = `Đã đạt giới hạn tối đa ${MAX_IMAGES} ảnh ref cho ${clip.id}. Hãy gỡ bớt 1 ảnh trước.`;
        announce(copyNotice);
        render();
        return;
      }
      current.push(assetId);
      copyNotice = '';
    }
    userOverrides[clip.id] = current;
    saveOverrides(userOverrides);
    announce(`Đã cập nhật tham chiếu cho ${clip.id}.`);
    render();
  }

  function movePick(clip, assetId, delta) {
    const current = [...getActivePicks(clip)];
    const idx = current.indexOf(assetId);
    const nextIdx = idx + delta;
    if (idx < 0 || nextIdx < 0 || nextIdx >= current.length) return;
    [current[idx], current[nextIdx]] = [current[nextIdx], current[idx]];
    userOverrides[clip.id] = current;
    saveOverrides(userOverrides);
    copyNotice = `Đã đổi vị trí ${assetId} trong ${clip.id}. Kiểm tra lại chỉ số slot trong Prompt.`;
    announce(copyNotice);
    render();
  }

  function resetClipPicks(clip) {
    delete userOverrides[clip.id];
    saveOverrides(userOverrides);
    copyNotice = 'Đã khôi phục mặc định của Agent cho clip này.';
    announce(copyNotice);
    render();
  }

  function buildClipExport(clip) {
    const assigned = assignSlots(getActivePicks(clip));
    const defaults = new Set(getAgentDefaults(clip));
    const counts = countKinds(assigned);
    const drift = getSlotDrift(clip);
    return {
      clip_id: clip.id,
      scene_id: clip.scene_id,
      label: clip.label,
      duration_seconds: clip.duration_seconds,
      selection_source: isModified(clip) ? 'user_edited' : 'agent_default',
      counts,
      prompt_rebind_required: drift.length > 0,
      slot_changes: drift,
      references: assigned.map(({ slot, item }) => ({
        slot,
        asset_id: item.id,
        label: item.label,
        kind: item.kind,
        category: item.category,
        status: item.status,
        metric: item.metric,
        path: item.path,
        picked_by: defaults.has(item.id) ? 'agent_default' : 'user_added',
      })),
    };
  }

  function statusBadge(status) {
    if (status === 'approved') return '<span class="pill ok">Đã duyệt</span>';
    if (status === 'ready') return '<span class="pill ok">Sẵn sàng</span>';
    if (status === 'awaiting_approval') return '<span class="pill amber">Chờ duyệt</span>';
    if (status === 'needs_revision') return '<span class="pill warn">Cần sửa</span>';
    return '<span class="pill">Chưa tạo</span>';
  }

  // Update header status & summary
  const approvedSamples = (data.character_plan?.sample_review?.samples ?? []).filter(s => s.status === 'approved').length;
  const totalSamples = (data.character_plan?.sample_review?.samples ?? []).length;
  document.querySelector('.status').textContent =
    approvedSamples && approvedSamples === totalSamples
      ? `Đã duyệt ${approvedSamples}/${totalSamples} sheet gốc · Chọn Ref AI`
      : 'Chờ duyệt character sheet';

  summary.textContent = data.clips.length + ' clip · ' + catalog.length + ' item trong kho ref · '
    + formatTime(data.total_planned_seconds) + ' dự kiến · '
    + data.cost.new_provider_jobs + ' job Seedance';

  function figure({label, src, note = '', video = false}) {
    const media = video
      ? '<video controls playsinline preload="metadata" src="' + path(src) + '" aria-label="' + escape(label) + '"></video>'
      : '<a href="' + path(src) + '" target="_blank" rel="noopener"><img loading="lazy" src="' + path(src) + '" alt="' + escape(label) + '"></a>';
    return '<figure>' + media + '<figcaption><strong>' + escape(label)
      + '</strong>' + escape(note) + '</figcaption></figure>';
  }

  function scriptPanel(clip) {
    const timed = clip.shots.some(shot => shot.performance?.length);
    return (timed ? '<h3>Lời thoại và nhịp diễn</h3>' : '<h3>Lời thoại theo clip</h3>') + '<ol class="script">'
      + clip.shots.flatMap(shot => shot.performance?.length
        ? shot.performance.map(beat =>
          '<li class="cue"><time>' + formatCueTime(beat.start_seconds) + '–' + formatCueTime(beat.end_seconds)
          + '</time><div>' + (beat.text ? '<strong>' + escape(speakerLabel(beat.speaker)) + '</strong> · ' + escape(beat.text) : '<strong>Khoảng lặng</strong>')
          + '<p>' + escape(beat.note) + '</p></div></li>')
        : shot.dialogue.map(line =>
          '<li><strong>' + escape(speakerLabel(line.speaker)) + '</strong> · ' + escape(line.text) + '</li>')).join('')
      + '</ol><details><summary>' + (timed ? 'Kịch bản gốc trước bản sửa' : 'Kịch bản gốc của cảnh') + '</summary><ol class="script">'
      + clip.script.map(line => '<li><strong>' + escape(speakerLabel(line.speaker)) + '</strong> · ' + escape(line.text) + '</li>').join('')
      + '</ol></details>';
  }

  function storyboardPanel(clip) {
    return '<h3>Shot list V2</h3><ol class="shots">' + clip.shots.map(shot =>
      '<li class="shot"><time>' + formatTime(shot.start_seconds) + '–' + formatTime(shot.end_seconds)
      + '</time><div><strong>' + escape(shot.camera) + ' · ' + escape(shot.label) + '</strong>'
      + '<p>' + escape(shot.direction) + '</p>'
      + (shot.character_refs?.length ? '<p><strong>Asset nhân vật đề xuất</strong> · ' + escape(shot.character_refs.join(' · ')) + '</p>' : '')
      + (shot.character_transition ? '<p>' + escape(shot.character_transition) + '</p>' : '')
      + (shot.reference_slots.length ? '<p class="label">' + escape(shot.reference_slots.join(' · ')) + '</p>' : '')
      + '</div></li>').join('') + '</ol><details><summary>Storyboard gốc dùng đối chiếu</summary>'
      + figure({label: clip.scene_id, src: clip.storyboard_path, note: 'Hình gốc của cảnh. Thứ tự shot V2 nằm phía trên.'})
      + '</details>';
  }

  function disconnectWireObserver() {
    if (wireObserver) {
      wireObserver.disconnect();
      wireObserver = null;
    }
  }

  function drawClipWires() {
    const canvas = main.querySelector('#clip-node-canvas');
    const svg = main.querySelector('#clip-node-wires');
    if (!canvas || !svg) return;
    const rect = canvas.getBoundingClientRect();
    const w = canvas.scrollWidth;
    const h = canvas.scrollHeight;
    svg.setAttribute('viewBox', `0 0 ${w} ${h}`);
    svg.setAttribute('width', String(w));
    svg.setAttribute('height', String(h));

    const pos = el => {
      const r = el.getBoundingClientRect();
      return {
        x: r.left - rect.left + r.width / 2,
        y: r.top - rect.top + r.height / 2,
      };
    };

    const paths = [];
    canvas.querySelectorAll('[data-single-out]').forEach(outEl => {
      const assetId = outEl.dataset.singleOut;
      const inEl = canvas.querySelector(`[data-single-in="${CSS.escape(assetId)}"]`);
      if (!inEl) return;
      const p1 = pos(outEl);
      const p2 = pos(inEl);
      const dx = Math.max(48, Math.abs(p2.x - p1.x) * 0.5);
      const d = `M ${p1.x.toFixed(1)} ${p1.y.toFixed(1)} C ${(p1.x + dx).toFixed(1)} ${p1.y.toFixed(1)}, ${(p2.x - dx).toFixed(1)} ${p2.y.toFixed(1)}, ${p2.x.toFixed(1)} ${p2.y.toFixed(1)}`;
      const color = outEl.dataset.wireColor || '#b0dad8';
      const custom = outEl.dataset.wireCustom === '1';
      paths.push(`<path d="${d}" fill="none" stroke="${color}" stroke-width="2.1" stroke-opacity="0.9"${custom ? ' stroke-dasharray="6 4"' : ''}/>`);
    });
    svg.innerHTML = paths.join('');
  }

  function observeClipWires() {
    disconnectWireObserver();
    const canvas = main.querySelector('#clip-node-canvas');
    if (!canvas) return;
    requestAnimationFrame(() => drawClipWires());
    if (typeof ResizeObserver !== 'undefined') {
      wireObserver = new ResizeObserver(() => drawClipWires());
      wireObserver.observe(canvas);
    }
    canvas.querySelectorAll('img, video').forEach(media => {
      media.addEventListener('load', drawClipWires, { once: true });
      media.addEventListener('loadedmetadata', drawClipWires, { once: true });
    });
  }

  function renderClipRefNode({ slot, item }, index, total, defaultsSet) {
    const isAgentDefault = defaultsSet.has(item.id);
    const color = isAgentDefault ? (CATEGORY_COLORS[item.category] ?? '#b0dad8') : '#f0cb92';
    const thumb = item.path
      ? (item.kind === 'video'
        ? `<video muted playsinline preload="metadata" src="${path(item.path)}"></video>`
        : item.kind === 'audio'
          ? `<span>♪ Audio</span>`
          : `<a href="${path(item.path)}" target="_blank" rel="noopener"><img loading="lazy" src="${path(item.path)}" alt="${escape(item.label)}"></a>`)
      : `<span>${escape(item.id)}</span>`;

    return `<article class="clip-ref-node${isAgentDefault ? '' : ' is-custom'}">
      <div class="clip-ref-node-head">
        <div class="clip-ref-node-head-left">
          <span class="pill slot">${escape(slot)}</span>
          <strong>${escape(item.id)}</strong>
        </div>
        <div class="reorder-btns">
          <button type="button" class="btn-icon" data-move-up="${escape(item.id)}" aria-label="Đẩy ${escape(item.id)} lên" title="Đẩy lên"${index === 0 ? ' disabled' : ''}>↑</button>
          <button type="button" class="btn-icon" data-move-down="${escape(item.id)}" aria-label="Đẩy ${escape(item.id)} xuống" title="Đẩy xuống"${index === total - 1 ? ' disabled' : ''}>↓</button>
          ${statusBadge(item.status)}
        </div>
      </div>
      <div class="clip-ref-node-body">
        <div class="graph-node-thumb">${thumb}</div>
        <div class="graph-node-text">
          <div class="graph-node-title">${escape(item.label)}</div>
          <div class="graph-node-sub">${escape(item.metric || item.role)}</div>
          ${item.kind === 'audio' && item.path ? `<audio class="audio-mini" controls preload="metadata" src="${path(item.path)}"></audio>` : ''}
        </div>
      </div>
      <div class="clip-ref-node-foot">
        <span class="pill ${isAgentDefault ? '' : 'amber'}">${isAgentDefault ? 'Agent chọn' : 'Bạn thêm'}</span>
        <button type="button" class="btn btn-ghost" data-remove-pick="${escape(item.id)}">Gỡ dây</button>
      </div>
      <span class="port-dot out" data-single-out="${escape(item.id)}" data-wire-color="${color}" data-wire-custom="${isAgentDefault ? '0' : '1'}" style="background:${color}"></span>
    </article>`;
  }

  function refsPanel(clip, join) {
    const defaults = getAgentDefaults(clip);
    const defaultsSet = new Set(defaults);
    const activeIds = getActivePicks(clip);
    const activeSet = new Set(activeIds);
    const assigned = assignSlots(activeIds);
    const counts = countKinds(assigned);
    const modified = isModified(clip);
    const drift = getSlotDrift(clip);
    const missingAssigned = assigned.filter(s => s.item.status === 'missing' || !s.item.path);

    const clipIdx = data.clips.findIndex(c => c.id === clip.id);
    const prevClip = clipIdx > 0 ? data.clips[clipIdx - 1] : null;
    const nextClip = clipIdx >= 0 && clipIdx < data.clips.length - 1 ? data.clips[clipIdx + 1] : null;
    const slotById = Object.fromEntries(assigned.map(s => [s.item.id, s.slot]));

    const q = poolQuery.trim().toLowerCase();
    const filteredPool = catalog.filter(item => {
      if (activeCategory !== 'all' && item.category !== activeCategory) return false;
      if (!q) return true;
      return `${item.id} ${item.label} ${item.role} ${item.metric} ${item.note}`.toLowerCase().includes(q);
    });

    const pickerBar = `<section class="picker-bar" aria-label="Tóm tắt slot tham chiếu AI">
      <div class="quota-group">
        <span class="pill ${counts.images > MAX_IMAGES ? 'warn' : 'slot'}">Ảnh: ${counts.images}/${MAX_IMAGES}</span>
        <span class="pill ${counts.videos > MAX_VIDEOS ? 'warn' : 'slot'}">Video: ${counts.videos}/${MAX_VIDEOS}</span>
        <span class="pill ${counts.audios > MAX_AUDIOS ? 'warn' : 'slot'}">Audio: ${counts.audios}/${MAX_AUDIOS}</span>
        <span class="pill ${modified ? 'amber' : 'ok'}">${modified ? 'Bạn đã chỉnh tay' : 'Mặc định của Agent'}</span>
        ${copyNotice ? `<span class="copy-feedback">${escape(copyNotice)}</span>` : ''}
      </div>
      <div class="picker-actions">
        ${modified ? '<button type="button" class="btn" id="reset-clip-picks">Khôi phục mặc định</button>' : ''}
        <button type="button" class="btn btn-primary" id="copy-clip-picks">Copy JSON slot</button>
        <button type="button" class="btn" id="download-all-picks">Tải picks & lệnh lưu</button>
      </div>
    </section>`;

    const driftBanner = drift.length
      ? `<div class="alert-banner warn" role="alert">
          <strong>⚠ Lệch chỉ số slot so với Prompt nháp — cần rebind prompt trước khi gửi Seedance:</strong>
          <ul class="drift-list">${drift.map(d =>
            `<li><code>${escape(d.asset_id)}</code> (${escape(d.label)}): <code>${escape(d.old_slot)}</code> → <code>${escape(d.new_slot)}</code></li>`
          ).join('')}</ul>
        </div>`
      : '';

    const missingBanner = missingAssigned.length
      ? `<div class="alert-banner info">
          <strong>Lưu ý tiền kỳ:</strong> Clip này đang nối dây <strong>${missingAssigned.length}</strong> asset chưa sinh ảnh (${missingAssigned.map(s => `<code>${escape(s.item.id)}</code>`).join(', ')}). Pipeline sẽ chặn gửi Seedance cho tới khi các file này có mặt trên đĩa.
        </div>`
      : '';

    const handoffBanner = lastExportCmd
      ? `<div class="alert-banner info">
          <strong>Khép kín vòng handoff về <code>checkpoint.json</code>:</strong> Chạy lệnh sau để nạp lựa chọn vừa tải vào checkpoint và kiểm tra quota / slot drift:
          <code>${escape(lastExportCmd)}</code>
        </div>`
      : '';

    const outPreview = clip.v1_evidence_path
      ? `<div class="clip-out-preview"><video controls playsinline preload="metadata" src="${path(clip.v1_evidence_path)}" aria-label="Take đối chiếu ${escape(clip.id)}"></video></div>
         <div class="label">Video trên là take V1 để đối chiếu nhịp; bản V2 đang chờ duyệt ref trước khi gửi Seedance.</div>`
      : `<div class="clip-out-preview"><div class="clip-out-pending"><strong>Chờ tạo video V2</strong><span>Seedance 2.5 Flash · ${clip.duration_seconds}s · 0 job đã gửi</span></div></div>`;

    const nodeGraphSection = `<div>
      <h3>Sơ đồ Node của ${escape(clip.id)} (${assigned.length} input nối dây → Output clip)</h3>
      <p class="label" style="margin:4px 0 12px">Dùng nút <strong>↑ / ↓</strong> để đổi thứ tự slot <code>@Image</code> / <code>@Video</code> / <code>@Audio</code>, bấm <strong>Gỡ dây</strong> hoặc tick thêm từ kho bên dưới.</p>
      <div class="clip-node-canvas-wrap">
        <div class="clip-node-canvas" id="clip-node-canvas">
          <svg class="clip-node-wires" id="clip-node-wires" aria-hidden="true"></svg>
          <div class="clip-ref-stack">
            ${assigned.length
              ? assigned.map((s, i) => renderClipRefNode(s, i, assigned.length, defaultsSet)).join('')
              : '<div class="clip-ref-node"><div class="clip-ref-node-body"><span class="label">Chưa nối dây tham chiếu nào. Tick chọn ở kho bên dưới.</span></div></div>'}
          </div>
          <div></div>
          <div class="clip-out-col">
            <article class="clip-out-node">
              <div class="clip-out-node-head">
                <strong>${clipIdx + 1}. ${escape(clip.id)} · ${escape(clip.label)}</strong>
                <span class="pill slot">${clip.duration_seconds}s · ${clip.shots.length} shot</span>
              </div>
              <div class="clip-out-node-body">
                <div class="clip-out-ports">
                  ${assigned.length ? assigned.map(({ slot, item }) => {
                    const isDef = defaultsSet.has(item.id);
                    const color = isDef ? (CATEGORY_COLORS[item.category] ?? '#b0dad8') : '#f0cb92';
                    return `<div class="clip-out-port">
                      <span class="port-dot in" data-single-in="${escape(item.id)}" style="background:${color}"></span>
                      <strong>${escape(slot)}</strong>
                      <span>${escape(item.id)} · ${escape(item.label)}</span>
                    </div>`;
                  }).join('') : '<div class="clip-out-port"><span>Chưa có cổng input</span></div>'}
                </div>
                ${outPreview}
                <div class="clip-out-meta">
                  <div><strong>Trạng thái vào:</strong> ${escape(clip.entry_state)}</div>
                  <div><strong>Kết thúc clip:</strong> ${escape(clip.exit_state)}</div>
                  ${join?.sound_bridge ? `<div><strong>Cầu âm thanh:</strong> ${escape(join.sound_bridge)}</div>` : ''}
                </div>
                <div class="clip-out-nav">
                  ${prevClip ? `<a class="btn btn-ghost" href="#${escape(prevClip.id)}">← ${escape(prevClip.id)}</a>` : '<span></span>'}
                  ${nextClip ? `<a class="btn btn-ghost" href="#${escape(nextClip.id)}">${escape(nextClip.id)} →</a>` : '<span></span>'}
                </div>
              </div>
            </article>
          </div>
        </div>
      </div>
    </div>`;

    const poolSection = `<div>
      <div class="pool-controls">
        <h3>Kho chọn item tham chiếu (${filteredPool.length}/${catalog.length})</h3>
        <input type="search" id="pool-search" class="pool-search" value="${escape(poolQuery)}" placeholder="Tìm theo ID, nhân vật, đạo cụ, audio..." aria-label="Tìm item tham chiếu">
      </div>
      <div class="filter-bar" style="margin-bottom:10px">
        <div class="filter-pills" role="group" aria-label="Lọc kho tham chiếu">
          ${CATEGORIES.map(([key, label]) =>
            `<button type="button" class="filter-btn" data-cat="${key}" aria-pressed="${activeCategory === key}">${label}</button>`
          ).join('')}
        </div>
      </div>
      <div class="pool-grid">
        ${filteredPool.map(item => {
          const checked = activeSet.has(item.id);
          const isDef = defaultsSet.has(item.id);
          const thumb = item.path
            ? (item.kind === 'video'
              ? `<video muted playsinline preload="metadata" src="${path(item.path)}"></video>`
              : item.kind === 'audio'
                ? `<span>♪ Audio</span>`
                : `<img loading="lazy" src="${path(item.path)}" alt="">`)
            : `<span>${escape(item.id)}</span>`;
          return `<label class="pick-card${checked ? ' is-picked' : ''}">
            <div class="pick-card-top">
              <input type="checkbox" data-toggle-pick="${escape(item.id)}"${checked ? ' checked' : ''}>
              <div class="pick-card-thumb">${thumb}</div>
              <div class="pick-card-info">
                <strong>${escape(item.id)} · ${escape(item.label)}</strong>
                <div class="pick-card-badges">
                  ${checked ? `<span class="pill slot">${escape(slotById[item.id])}</span>` : ''}
                  ${statusBadge(item.status)}
                  ${isDef ? '<span class="pill">Agent đề xuất</span>' : ''}
                </div>
              </div>
            </div>
            <div class="pick-card-desc">${escape(item.metric ? item.metric + ' — ' : '')}${escape(item.note)}</div>
          </label>`;
        }).join('')}
      </div>
    </div>`;

    const rulesSection = `<details>
      <summary>Quy chuẩn sheet 3:2 (Height / Size) & biên bản duyệt</summary>
      <div class="panel" style="margin-top:10px">
        <p>${escape(data.character_plan?.sheet_rules?.layout ?? '')}</p>
        <div class="sheet-layout" aria-label="Sơ đồ bố cục chuẩn 3:2">
          <div><strong>BODY (52% trái)</strong><p>${escape(data.character_plan?.sheet_rules?.body ?? '')}</p></div>
          <div><strong>FACE (48% phải)</strong><p>${escape(data.character_plan?.sheet_rules?.head ?? '')}</p></div>
        </div>
        ${data.character_plan?.sheet_rules?.size_label ? `<p class="label"><strong>Nhãn kích thước:</strong> ${escape(data.character_plan.sheet_rules.size_label)}</p>` : ''}
        <p><a href="${path('artifacts/chapter-01-v2/character-sheet-review.json')}" target="_blank" rel="noopener">Mở biên bản review & prompt chuẩn</a></p>
      </div>
    </details>`;

    const promptSection = `<details${drift.length ? ' open' : ''}>
      <summary>Prompt nháp theo timecode${drift.length ? ' (⚠ cần cập nhật lại slot @Image/@Video)' : ''}</summary>
      <pre>${escape(clip.prompt)}</pre>
    </details>`;

    return pickerBar + driftBanner + missingBanner + handoffBanner + nodeGraphSection + poolSection + rulesSection + promptSection;
  }

  function renderLibraryView() {
    disconnectWireObserver();
    const filtered = catalog.filter(item => libraryCategory === 'all' || item.category === libraryCategory);
    const totalModified = data.clips.filter(isModified).length;

    const matrixHeader = `<tr>
      <th>Item tham chiếu</th>
      <th>Trạng thái</th>
      ${data.clips.map(c => `<th class="num"><a href="#${escape(c.id)}">${escape(c.id)}</a></th>`).join('')}
    </tr>`;

    const matrixRows = filtered.map(item => {
      return `<tr>
        <td><strong>${escape(item.id)}</strong> · ${escape(item.label)}<div class="label">${escape(item.metric || item.role)}</div></td>
        <td>${statusBadge(item.status)}</td>
        ${data.clips.map(c => {
          const active = getActivePicks(c);
          const defs = new Set(getAgentDefaults(c));
          const isOn = active.includes(item.id);
          const isCustom = isOn !== defs.has(item.id);
          const assigned = assignSlots(active);
          const slot = assigned.find(s => s.item.id === item.id)?.slot ?? '';
          const shortSlot = slot.replace('@Image', 'I').replace('@Video', 'V').replace('@Audio', 'A');
          return `<td class="num">
            <button type="button"
              class="matrix-cell-btn${isOn ? ' is-on' : ''}${isCustom ? ' is-custom' : ''}"
              data-matrix-clip="${escape(c.id)}"
              data-matrix-asset="${escape(item.id)}"
              title="${isOn ? 'Đang chọn (' + slot + ') — bấm để bỏ' : 'Bấm để thêm vào ' + c.id}">
              ${isOn ? escape(shortSlot) : '—'}
            </button>
          </td>`;
        }).join('')}
      </tr>`;
    }).join('');

    const quotaRow = `<tr>
      <td colspan="2"><strong>Tổng slot / clip (tối đa 10I · 5V · 5A)</strong></td>
      ${data.clips.map(c => {
        const counts = countKinds(assignSlots(getActivePicks(c)));
        const over = counts.images > MAX_IMAGES || counts.videos > MAX_VIDEOS || counts.audios > MAX_AUDIOS;
        return `<td class="num"><span class="pill ${over ? 'warn' : 'slot'}">${counts.images}I·${counts.videos}V·${counts.audios}A</span></td>`;
      }).join('')}
    </tr>`;

    const galleryCards = filtered.map(item => {
      const usedIn = data.clips.filter(c => getActivePicks(c).includes(item.id)).map(c => c.id);
      const media = item.path
        ? (item.kind === 'video'
          ? `<video controls playsinline preload="metadata" src="${path(item.path)}" aria-label="${escape(item.label)}"></video>`
          : item.kind === 'audio'
            ? `<div class="slot-card-placeholder"><strong>♪ ${escape(item.id)}</strong><audio class="audio-mini" controls preload="metadata" src="${path(item.path)}"></audio></div>`
            : `<a href="${path(item.path)}" target="_blank" rel="noopener"><img loading="lazy" src="${path(item.path)}" alt="${escape(item.label)}"></a>`)
        : `<div class="slot-card-placeholder"><strong>${escape(item.id)}</strong><span>${escape(item.role)}</span><span>Chưa tạo ảnh</span></div>`;

      return `<article class="slot-card">
        <div class="slot-card-media">${media}</div>
        <div class="slot-card-body">
          <div class="slot-card-head">
            <span class="pill">${escape(item.role)}</span>
            ${statusBadge(item.status)}
          </div>
          <div class="slot-card-title">${escape(item.id)} · ${escape(item.label)}</div>
          <div class="slot-card-meta">${escape(item.metric)}</div>
          <p class="pick-card-desc">${escape(item.note)}</p>
          <div class="slot-card-foot">
            <span class="label">${usedIn.length ? 'Dùng ở: ' + escape(usedIn.join(', ')) : 'Chưa gán clip'}</span>
            ${item.promptPath ? `<a href="${path(item.promptPath)}" target="_blank" rel="noopener">Prompt</a>` : ''}
          </div>
        </div>
      </article>`;
    }).join('');

    main.innerHTML = `<article class="stage">
      <div class="stage-title">
        <h2>Kho Reference AI · Toàn bộ ${escape(data.chapter)}</h2>
        <span class="meta">${catalog.length} item · ${data.clips.length} clip</span>
      </div>
      <section class="picker-bar">
        <div class="quota-group">
          <span class="pill ok">Đã có media: ${catalog.filter(i => i.path).length}/${catalog.length}</span>
          <span class="pill ${totalModified ? 'amber' : 'ok'}">${totalModified ? totalModified + ' clip đã chỉnh tay' : 'Tất cả đang dùng mặc định Agent'}</span>
          ${copyNotice ? `<span class="copy-feedback">${escape(copyNotice)}</span>` : ''}
        </div>
        <div class="picker-actions">
          ${totalModified ? '<button type="button" class="btn" id="reset-all-picks">Khôi phục tất cả mặc định</button>' : ''}
          <button type="button" class="btn btn-primary" id="download-all-picks">Tải reference-picks.json</button>
        </div>
      </section>

      <div class="panel" style="margin-top:18px">
        <div class="filter-bar">
          <h3>Ma trận Pick Reference theo clip (bấm ô để bật / tắt nhanh)</h3>
          <div class="filter-pills" role="group" aria-label="Lọc kho tham chiếu">
            ${CATEGORIES.map(([key, label]) =>
              `<button type="button" class="filter-btn" data-lib-cat="${key}" aria-pressed="${libraryCategory === key}">${label}</button>`
            ).join('')}
          </div>
        </div>
        <div class="table-wrap">
          <table class="ref-matrix">
            <thead>${matrixHeader}</thead>
            <tbody>${matrixRows}${quotaRow}</tbody>
          </table>
        </div>

        <h3>Danh mục trực quan (${filtered.length} mục)</h3>
        <div class="slot-strip">${galleryCards}</div>
      </div>
    </article>`;

    main.querySelectorAll('[data-lib-cat]').forEach(btn => btn.addEventListener('click', () => {
      libraryCategory = btn.dataset.libCat;
      render();
    }));

    main.querySelectorAll('[data-matrix-clip]').forEach(btn => btn.addEventListener('click', () => {
      const targetClip = data.clips.find(c => c.id === btn.dataset.matrixClip);
      if (targetClip) togglePick(targetClip, btn.dataset.matrixAsset);
    }));

    main.querySelector('#reset-all-picks')?.addEventListener('click', () => {
      userOverrides = {};
      saveOverrides(userOverrides);
      copyNotice = 'Đã khôi phục toàn bộ về mặc định của Agent.';
      announce(copyNotice);
      render();
    });

    main.querySelector('#download-all-picks')?.addEventListener('click', downloadAllPicks);
  }

  function downloadAllPicks() {
    const payload = {
      project: data.title,
      chapter: data.chapter,
      exported_at: new Date().toISOString(),
      clips: data.clips.map(buildClipExport),
    };
    const blob = new Blob([JSON.stringify(payload, null, 2) + '\n'], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'chapter-01-v2-reference-picks.json';
    a.click();
    URL.revokeObjectURL(url);
    lastExportCmd = 'python3 tools/apply_reference_picks.py projects/christmas-of-hidden-blood/artifacts/chapter-01-v2/checkpoint.json ~/Downloads/chapter-01-v2-reference-picks.json';
    copyNotice = 'Đã tải chapter-01-v2-reference-picks.json';
    announce(copyNotice);
    render();
  }

  function blockingPanel(clip, join) {
    return '<h3>Vị trí và trạng thái cần giữ</h3><p><strong>Vào clip</strong> · ' + escape(clip.entry_state)
      + '</p><p><strong>Cuối clip</strong> · ' + escape(clip.exit_state) + '</p>'
      + (join ? '<p><strong>Quyết định sketch</strong> · ' + escape(join.geometry_decision) + '</p>' : '')
      + figure({label: 'Sơ đồ blocking Chapter 1', src: data.blocking_path, note: 'Sơ đồ chung của tiệm bánh và Mill Street.'});
  }

  function previsPanel(clip) {
    if (clip.scene_id === 'C01-S01' || clip.id === 'street-01') {
      return '<h3>Blocking của shot này</h3><p>Đối chiếu vị trí và trục máy trong sơ đồ chung.</p>'
        + figure({label: 'Sơ đồ Chapter 1', src: data.blocking_path});
    }
    if (clip.id === 'stop-03') {
      return '<h3>Đường trống · Vị trí tay và áo</h3><div class="grid">'
        + data.previs.coat.views.map(view => figure({label: view.title, src: view.path, note: view.note})).join('')
        + '</div><a href="' + path(data.previs.coat.blend) + '">Tải scene Blender</a>';
    }
    const input = clip.inputs.find(ref => data.refs[ref.asset_id]?.kind === 'video');
    if (!input) {
      return '<h3>Blender previs</h3><p class="label">Clip này không dùng video motion previs riêng.</p>'
        + figure({label: 'Sơ đồ Chapter 1', src: data.blocking_path});
    }
    const motion = data.refs[input.asset_id];
    const clearance = data.previs.motion_check.minimum_tire_clearance_m * 100;
    const doorCheck = data.previs.door_check;
    const doorRef = doorCheck?.clips.includes(clip.id) ? data.refs[doorCheck.reference_asset_id] : null;
    return '<h3>Đường xe trên Mill Street</h3><p>Mép lốp cách bó vỉa ít nhất '
      + clearance.toLocaleString('vi-VN') + ' cm trong mô hình Blender.</p><div class="grid">'
      + figure({label: input.slot + ' · Góc M9 gửi Seedance', src: motion.path, video: true,
        note: 'Đoạn tương ứng frame ' + motion.source.frames.join('–') + ' từ scene.'})
      + figure({label: 'Góc ghép dùng để duyệt', src: data.previs.video, video: true})
      + figure({label: 'Góc trên xuống', src: data.previs.overhead, note: 'Dùng kiểm tra làn xe, bó vỉa và chỗ hai người đứng.'})
      + (doorRef ? figure({label: doorRef.label, src: doorRef.path, note: 'Đối chiếu vai hai người, bó vỉa và cửa trước bên vỉa hè.'}) : '')
      + '</div><a href="' + path(doorRef?.source.blend ?? data.previs.blend) + '">Tải scene Blender</a>'
      + (doorRef ? '<h3>Kiểm tra hướng cửa trước và sau khi tạo</h3><ul>'
        + doorCheck.review_requirements.map(item => '<li>' + escape(item) + '</li>').join('')
        + '</ul><details><summary>Khung V1 dùng đối chiếu</summary>' + figure({
          label: 'Lưới khung V1', src: doorCheck.v1_evidence[clip.id === 'stop-01' ? 'arrival' : 'departure'],
          note: 'Tư liệu phân tích lỗi của take trước.',
        }) + '</details>' : '');
  }

  function drawNodeWires() {
    const canvas = main.querySelector('#node-canvas');
    const svg = main.querySelector('#node-wires');
    if (!canvas || !svg) return;
    const canvasRect = canvas.getBoundingClientRect();
    const scale = graphZoom || 1;
    const w = canvas.scrollWidth;
    const h = canvas.scrollHeight;
    svg.setAttribute('viewBox', `0 0 ${w} ${h}`);
    svg.setAttribute('width', String(w));
    svg.setAttribute('height', String(h));

    const pos = el => {
      const r = el.getBoundingClientRect();
      return {
        x: (r.left - canvasRect.left + r.width / 2) / scale,
        y: (r.top - canvasRect.top + r.height / 2) / scale,
      };
    };

    const paths = [];
    for (const clip of data.clips) {
      const defaults = new Set(getAgentDefaults(clip));
      const active = getActivePicks(clip);
      for (const assetId of active) {
        const outPort = canvas.querySelector(`[data-ref-out="${CSS.escape(assetId)}"]`);
        const inPort = canvas.querySelector(`[data-clip-in="${CSS.escape(clip.id)}:${CSS.escape(assetId)}"]`);
        if (!outPort || !inPort) continue;

        const isHighlighted =
          (selectedNode.type === 'clip' && selectedNode.id === clip.id) ||
          (selectedNode.type === 'ref' && selectedNode.id === assetId);

        if (wireFocusOnly && !isHighlighted) continue;

        const p1 = pos(outPort);
        const p2 = pos(inPort);
        const dx = Math.max(70, Math.abs(p2.x - p1.x) * 0.48);
        const d = `M ${p1.x.toFixed(1)} ${p1.y.toFixed(1)} C ${(p1.x + dx).toFixed(1)} ${p1.y.toFixed(1)}, ${(p2.x - dx).toFixed(1)} ${p2.y.toFixed(1)}, ${p2.x.toFixed(1)} ${p2.y.toFixed(1)}`;
        const item = catalogById[assetId];
        const isCustom = !defaults.has(assetId);
        const stroke = isCustom ? '#f0cb92' : (CATEGORY_COLORS[item?.category] ?? '#b0dad8');
        const opacity = isHighlighted ? 0.95 : 0.16;
        const width = isHighlighted ? 2.4 : 1.3;
        const dash = isCustom ? ' stroke-dasharray="6 4"' : '';
        paths.push(`<path d="${d}" fill="none" stroke="${stroke}" stroke-width="${width}" stroke-opacity="${opacity}"${dash}/>`);
      }
    }

    for (let i = 0; i < data.clips.length - 1; i++) {
      const fromClip = data.clips[i];
      const toClip = data.clips[i + 1];
      const pOut = canvas.querySelector(`[data-cont-out="${CSS.escape(fromClip.id)}"]`);
      const pIn = canvas.querySelector(`[data-cont-in="${CSS.escape(toClip.id)}"]`);
      if (!pOut || !pIn) continue;
      const p1 = pos(pOut);
      const p2 = pos(pIn);
      const isHighlighted =
        selectedNode.type === 'clip' && (selectedNode.id === fromClip.id || selectedNode.id === toClip.id);
      const d = `M ${p1.x.toFixed(1)} ${p1.y.toFixed(1)} L ${p2.x.toFixed(1)} ${p2.y.toFixed(1)}`;
      paths.push(`<path d="${d}" fill="none" stroke="#f0cb92" stroke-width="${isHighlighted ? 2.2 : 1.4}" stroke-opacity="${isHighlighted ? 0.9 : 0.45}" stroke-dasharray="4 3"/>`);
    }

    svg.innerHTML = paths.join('');
  }

  function renderNodeInspector() {
    if (selectedNode.type === 'ref') {
      const item = catalogById[selectedNode.id] ?? catalog[0];
      const media = item.path
        ? (item.kind === 'video'
          ? `<video controls playsinline preload="metadata" src="${path(item.path)}"></video>`
          : item.kind === 'audio'
            ? `<div class="slot-card-placeholder" style="padding:18px"><strong>♪ ${escape(item.id)}</strong><audio class="audio-mini" controls preload="metadata" src="${path(item.path)}"></audio></div>`
            : `<a href="${path(item.path)}" target="_blank" rel="noopener"><img src="${path(item.path)}" alt="${escape(item.label)}"></a>`)
        : `<div class="slot-card-placeholder" style="padding:22px"><strong>${escape(item.id)}</strong><span>${escape(item.role)}</span><span>Chưa sinh ảnh</span></div>`;

      return `<aside class="node-inspector" aria-label="Chi tiết Reference Node">
        <div class="slot-card-head">
          <span class="pill slot">${escape(item.id)}</span>
          ${statusBadge(item.status)}
        </div>
        <h3>${escape(item.label)}</h3>
        <div class="inspector-preview">${media}</div>
        <div class="label"><strong>${escape(item.metric || item.role)}</strong></div>
        <p class="pick-card-desc">${escape(item.note)}</p>
        ${item.promptPath ? `<p><a href="${path(item.promptPath)}" target="_blank" rel="noopener">Xem prompt gốc</a></p>` : ''}
        <div>
          <strong style="font-size:.85rem">Gắn dây vào các clip (tick để nối / ngắt):</strong>
          <div class="inspector-list" style="margin-top:7px">
            ${data.clips.map(c => {
              const active = getActivePicks(c);
              const on = active.includes(item.id);
              const def = getAgentDefaults(c).includes(item.id);
              const slot = assignSlots(active).find(s => s.item.id === item.id)?.slot ?? '';
              const shortSlot = slot.replace('@Image', 'I').replace('@Video', 'V').replace('@Audio', 'A');
              return `<label class="inspector-check${on ? ' is-on' : ''}">
                <input type="checkbox" data-node-wire-clip="${escape(c.id)}" data-node-wire-asset="${escape(item.id)}"${on ? ' checked' : ''}>
                <span class="ic-id">${escape(c.id)}</span>
                <span class="ic-label">${escape(c.label)}</span>
                ${on ? `<span class="pill slot">${escape(shortSlot)}</span>` : (def ? '<span class="pill">mặc định</span>' : '')}
              </label>`;
            }).join('')}
          </div>
        </div>
      </aside>`;
    }

    const clip = data.clips.find(c => c.id === selectedNode.id) ?? data.clips[0];
    const defaults = new Set(getAgentDefaults(clip));
    const active = getActivePicks(clip);
    const activeSet = new Set(active);
    const assigned = assignSlots(active);
    const counts = countKinds(assigned);
    const modified = isModified(clip);
    const slotById = Object.fromEntries(assigned.map(s => [s.item.id, s.slot]));

    return `<aside class="node-inspector" aria-label="Chi tiết Clip Node">
      <div class="slot-card-head">
        <span class="pill slot">${escape(clip.id)} · ${clip.duration_seconds}s</span>
        <span class="pill ${modified ? 'amber' : 'ok'}">${modified ? 'Đã chỉnh tay' : 'Agent mặc định'}</span>
      </div>
      <h3>${escape(clip.label)}</h3>
      <div class="quota-group">
        <span class="pill ${counts.images > MAX_IMAGES ? 'warn' : 'slot'}">Ảnh: ${counts.images}/${MAX_IMAGES}</span>
        <span class="pill ${counts.videos > MAX_VIDEOS ? 'warn' : 'slot'}">Video: ${counts.videos}/${MAX_VIDEOS}</span>
        <span class="pill ${counts.audios > MAX_AUDIOS ? 'warn' : 'slot'}">Audio: ${counts.audios}/${MAX_AUDIOS}</span>
      </div>
      <p class="pick-card-desc"><strong>Vào cảnh:</strong> ${escape(clip.entry_state)}</p>
      <div class="picker-actions">
        <a class="btn btn-ghost" href="#${escape(clip.id)}">Mở node riêng của clip</a>
        ${modified ? `<button type="button" class="btn btn-ghost" id="node-reset-clip">Khôi phục mặc định</button>` : ''}
      </div>
      <div>
        <strong style="font-size:.85rem">Nối / ngắt dây tham chiếu cho ${escape(clip.id)}:</strong>
        <div class="inspector-list" style="margin-top:7px">
          ${catalog.map(item => {
            const on = activeSet.has(item.id);
            const isDef = defaults.has(item.id);
            const shortSlot = on ? slotById[item.id].replace('@Image', 'I').replace('@Video', 'V').replace('@Audio', 'A') : '';
            return `<label class="inspector-check${on ? ' is-on' : ''}">
              <input type="checkbox" data-node-wire-clip="${escape(clip.id)}" data-node-wire-asset="${escape(item.id)}"${on ? ' checked' : ''}>
              <span class="ic-id">${escape(item.id)}</span>
              <span class="ic-label">${escape(item.label)}</span>
              ${on ? `<span class="pill slot">${escape(shortSlot)}</span>` : (isDef ? '<span class="pill">Agent</span>' : '')}
            </label>`;
          }).join('')}
        </div>
      </div>
      <details>
        <summary>Prompt nháp theo timecode</summary>
        <pre style="font-size:.76rem;max-height:190px;overflow:auto">${escape(clip.prompt)}</pre>
      </details>
    </aside>`;
  }

  function renderNodeGraphView() {
    disconnectWireObserver();
    const groups = [
      ['character', 'Nhân vật (Height)'],
      ['prop', 'Đạo cụ (Size)'],
      ['location', 'Bối cảnh'],
      ['previs', 'Hình học & Previs'],
      ['audio', 'Âm thanh / Giọng (@Audio)'],
    ];

    const selectedClipSet = selectedNode.type === 'clip'
      ? new Set(getActivePicks(data.clips.find(c => c.id === selectedNode.id) ?? data.clips[0]))
      : null;

    const refColumnHtml = groups.map(([catKey, catLabel]) => {
      const items = catalog.filter(i => i.category === catKey);
      if (!items.length) return '';
      const color = CATEGORY_COLORS[catKey];
      return `<div class="node-group-label">${escape(catLabel)}</div>` + items.map(item => {
        const isSel = selectedNode.type === 'ref' && selectedNode.id === item.id;
        const isConnected = selectedNode.type === 'clip' ? selectedClipSet.has(item.id) : isSel;
        const dimmed = wireFocusOnly && !isConnected;
        const thumb = item.path
          ? (item.kind === 'video'
            ? `<video muted playsinline preload="metadata" src="${path(item.path)}"></video>`
            : item.kind === 'audio'
              ? `<span>♪ Audio</span>`
              : `<img loading="lazy" src="${path(item.path)}" alt="">`)
          : `<span>${escape(item.id)}</span>`;
        return `<button type="button" class="graph-node${isSel ? ' is-selected' : ''}${dimmed ? ' is-dimmed' : ''}" data-select-ref="${escape(item.id)}">
          <div class="graph-node-head">
            <span><i class="node-cat-bar" style="background:${color}"></i>${escape(item.id)}</span>
            ${statusBadge(item.status)}
          </div>
          <div class="graph-node-body">
            <div class="graph-node-thumb">${thumb}</div>
            <div class="graph-node-text">
              <div class="graph-node-title">${escape(item.label)}</div>
              <div class="graph-node-sub">${escape(item.metric || item.role)}</div>
            </div>
          </div>
          <span class="port-dot out" data-ref-out="${escape(item.id)}" style="background:${color}"></span>
        </button>`;
      }).join('');
    }).join('');

    const clipColumnHtml = data.clips.map((clip, idx) => {
      const active = getActivePicks(clip);
      const assigned = assignSlots(active);
      const counts = countKinds(assigned);
      const mod = isModified(clip);
      const isSel = selectedNode.type === 'clip' && selectedNode.id === clip.id;
      const isConnected = selectedNode.type === 'ref' ? active.includes(selectedNode.id) : isSel;
      const dimmed = wireFocusOnly && !isConnected;
      const over = counts.images > MAX_IMAGES || counts.videos > MAX_VIDEOS || counts.audios > MAX_AUDIOS;

      return `<div class="graph-node clip-node${isSel ? ' is-selected' : ''}${dimmed ? ' is-dimmed' : ''}" role="button" tabindex="0" data-select-clip="${escape(clip.id)}">
        ${idx > 0 ? `<span class="port-dot cont-in" data-cont-in="${escape(clip.id)}" title="Nối từ ${escape(data.clips[idx - 1].id)}"></span>` : ''}
        <div class="graph-node-head">
          <span>${idx + 1}. ${escape(clip.id)} · ${escape(clip.label)}</span>
          <span class="pill ${over ? 'warn' : 'slot'}">${counts.images}I·${counts.videos}V·${counts.audios}A</span>
        </div>
        <div class="clip-node-ports">
          ${assigned.length ? assigned.map(({ slot, item }) => {
            const color = CATEGORY_COLORS[item.category] ?? '#b0dad8';
            return `<div class="port-row">
              <span class="port-dot in" data-clip-in="${escape(clip.id)}:${escape(item.id)}" style="background:${color}"></span>
              <strong>${escape(slot)}</strong>
              <span>${escape(item.id)} · ${escape(item.label)}</span>
            </div>`;
          }).join('') : '<div class="port-row"><span>Chưa có dây tham chiếu</span></div>'}
        </div>
        <div class="clip-node-foot">
          <span>${clip.scene_id} · ${clip.duration_seconds}s</span>
          <span class="pill ${mod ? 'amber' : 'ok'}">${mod ? 'Đã chỉnh tay' : 'Agent chọn'}</span>
        </div>
        ${idx < data.clips.length - 1 ? `<span class="port-dot cont-out" data-cont-out="${escape(clip.id)}" title="Nối sang ${escape(data.clips[idx + 1].id)}"></span>` : ''}
      </div>`;
    }).join('');

    main.innerHTML = `<article class="node-stage">
      <div class="stage-title" style="margin-bottom:0">
        <h2>Sơ đồ toàn chương · ${escape(data.chapter)}</h2>
        <span class="meta">Bấm vào Reference Node hoặc Clip Node để soi dây và nối/ngắt trực tiếp</span>
      </div>
      <div class="node-toolbar">
        <div class="node-legend">
          <span class="legend-dot"><i style="background:#b0dad8"></i>Nhân vật</span>
          <span class="legend-dot"><i style="background:#f0cb92"></i>Đạo cụ / Chỉnh tay</span>
          <span class="legend-dot"><i style="background:#8ed1a4"></i>Bối cảnh</span>
          <span class="legend-dot"><i style="background:#c9a8f0"></i>Previs</span>
          <span class="legend-dot"><i style="background:#f2a7c3"></i>Audio</span>
        </div>
        <div class="picker-actions">
          <button type="button" class="filter-btn" id="toggle-wire-focus" aria-pressed="${wireFocusOnly}">Chỉ hiện dây node đang chọn</button>
          <button type="button" class="btn btn-ghost" id="zoom-out">−</button>
          <button type="button" class="btn btn-ghost" id="zoom-reset">${Math.round(graphZoom * 100)}%</button>
          <button type="button" class="btn btn-ghost" id="zoom-in">+</button>
          <button type="button" class="btn btn-primary btn-ghost" id="download-all-picks">Tải picks (.json)</button>
        </div>
      </div>

      <div class="node-workspace">
        <div class="node-canvas-wrap">
          <div class="node-canvas" id="node-canvas" style="zoom:${graphZoom}">
            <svg class="node-wires" id="node-wires" aria-hidden="true"></svg>
            <div class="node-col">
              <div class="node-col-title">Input Reference Nodes (${catalog.length})</div>
              ${refColumnHtml}
            </div>
            <div></div>
            <div class="node-col node-clips-col">
              <div class="node-col-title">Clip Sequence Nodes (${data.clips.length})</div>
              ${clipColumnHtml}
            </div>
          </div>
        </div>
        ${renderNodeInspector()}
      </div>
    </article>`;

    main.querySelectorAll('[data-select-ref]').forEach(btn => btn.addEventListener('click', () => {
      selectedNode = { type: 'ref', id: btn.dataset.selectRef };
      render();
    }));

    main.querySelectorAll('[data-select-clip]').forEach(el => {
      const select = () => {
        selectedNode = { type: 'clip', id: el.dataset.selectClip };
        render();
      };
      el.addEventListener('click', select);
      el.addEventListener('keydown', e => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          select();
        }
      });
    });

    main.querySelectorAll('[data-node-wire-clip]').forEach(input => input.addEventListener('change', () => {
      const targetClip = data.clips.find(c => c.id === input.dataset.nodeWireClip);
      if (targetClip) togglePick(targetClip, input.dataset.nodeWireAsset);
    }));

    main.querySelector('#node-reset-clip')?.addEventListener('click', () => {
      const targetClip = data.clips.find(c => c.id === selectedNode.id);
      if (targetClip) resetClipPicks(targetClip);
    });

    main.querySelector('#toggle-wire-focus')?.addEventListener('click', () => {
      wireFocusOnly = !wireFocusOnly;
      render();
    });

    main.querySelector('#zoom-out')?.addEventListener('click', () => {
      graphZoom = Math.max(0.7, +(graphZoom - 0.1).toFixed(2));
      render();
    });

    main.querySelector('#zoom-in')?.addEventListener('click', () => {
      graphZoom = Math.min(1.2, +(graphZoom + 0.1).toFixed(2));
      render();
    });

    main.querySelector('#zoom-reset')?.addEventListener('click', () => {
      graphZoom = 1;
      render();
    });

    main.querySelector('#download-all-picks')?.addEventListener('click', downloadAllPicks);

    requestAnimationFrame(() => drawNodeWires());
  }

  function renderSidebar(currentHash) {
    const isNode = currentHash === 'node-graph';
    const isLib = currentHash === 'ref-library';
    globalNav.innerHTML = `<a class="clip-link" href="#ref-library"${isLib ? ' aria-current="page"' : ''}>
      <span>Kho Reference AI</span>
      <small>Ma trận ${catalog.length} item × ${data.clips.length} clip</small>
    </a><a class="clip-link" href="#node-graph"${isNode ? ' aria-current="page"' : ''}>
      <span>Sơ đồ toàn chương</span>
      <small>Xem gộp tất cả dây ${data.clips.length} clip</small>
    </a>`;

    // Build Chapter -> Scene -> Clip hierarchy
    const chaptersMap = new Map();
    for (const clip of data.clips) {
      const chapterName = clip.chapter ?? data.chapter ?? 'Chapter 1';
      const sceneId = clip.scene_id ?? 'S01';
      if (!chaptersMap.has(chapterName)) chaptersMap.set(chapterName, new Map());
      const scenesMap = chaptersMap.get(chapterName);
      if (!scenesMap.has(sceneId)) scenesMap.set(sceneId, []);
      scenesMap.get(sceneId).push(clip);
    }

    const treeHtml = [...chaptersMap.entries()].map(([chapterName, scenesMap]) => {
      const scenesHtml = [...scenesMap.entries()].map(([sceneId, clips]) => {
        const sceneTitle = SCENE_TITLES[sceneId] ? `${sceneId} · ${SCENE_TITLES[sceneId]}` : sceneId;
        const clipsHtml = clips.map(item => {
          const counts = countKinds(assignSlots(getActivePicks(item)));
          const mod = isModified(item);
          const drift = getSlotDrift(item);
          return `<a class="clip-link${mod ? ' is-modified' : ''}" href="#${escape(item.id)}"${item.id === currentHash ? ' aria-current="true"' : ''}>
            <span>${escape(item.label)}</span>
            <small>${escape(item.id)} · ${item.duration_seconds}s · ${counts.images}I/${counts.videos}V/${counts.audios}A${drift.length ? ' · ⚠ lệch slot' : (mod ? ' · đã sửa' : '')}</small>
          </a>`;
        }).join('');
        return `<details class="scene-group" open>
          <summary><span>${escape(sceneTitle)}</span><span>${clips.length} clip</span></summary>
          <div class="scene-clips">${clipsHtml}</div>
        </details>`;
      }).join('');
      return `<details class="chapter-group" open>
        <summary><span>${escape(chapterName)}</span><span>${scenesMap.size} cảnh</span></summary>
        ${scenesHtml}
      </details>`;
    }).join('');

    nav.innerHTML = treeHtml;
  }

  function render() {
    const id = location.hash.slice(1) || 'clip-01';
    renderSidebar(id);

    if (id === 'node-graph') {
      renderNodeGraphView();
      return;
    }

    if (id === 'ref-library') {
      renderLibraryView();
      return;
    }

    const clip = data.clips.find(item => item.id === id) ?? data.clips[0];
    const join = data.joins.find(entry => entry.to === clip.id);
    const panels = {script: scriptPanel, storyboard: storyboardPanel, refs: refsPanel, blocking: blockingPanel, previs: previsPanel};

    main.innerHTML = '<article class="stage"><div class="stage-title"><h2>' + escape(clip.label) + '</h2>'
      + '<span class="meta">' + escape(clip.scene_id) + ' · ' + escape(clip.id) + ' · ' + clip.duration_seconds + ' giây</span></div>'
      + '<section class="join" aria-label="Kế hoạch nối cảnh">'
      + '<div><h3>Trạng thái vào</h3><p>' + escape(clip.entry_state) + '</p></div>'
      + '<div><h3>Hình mở</h3><p>' + escape(clip.shots[0].label) + '</p></div>'
      + '<div><h3>Cầu âm thanh</h3><p>' + escape(join?.sound_bridge ?? 'Gió đêm mở trước khi nghe tiếng quạt lò.') + '</p></div></section>'
      + '<div class="tabs" aria-label="Các mục checkpoint">' + tabs.map(([key, label]) =>
        '<button type="button" data-tab="' + key + '" aria-pressed="' + (key === tab) + '">' + label + '</button>').join('')
      + '</div><section class="panel">' + panels[tab](clip, join) + '</section></article>';

    main.querySelectorAll('[data-tab]').forEach(button => button.addEventListener('click', () => {
      tab = button.dataset.tab;
      copyNotice = '';
      render();
      main.querySelector('[data-tab="' + tab + '"]')?.focus();
    }));

    main.querySelectorAll('[data-cat]').forEach(btn => btn.addEventListener('click', () => {
      activeCategory = btn.dataset.cat;
      render();
    }));

    const searchInput = main.querySelector('#pool-search');
    if (searchInput) {
      searchInput.addEventListener('input', e => {
        poolQuery = e.target.value;
        const caret = e.target.selectionStart;
        render();
        const nextInput = main.querySelector('#pool-search');
        if (nextInput) {
          nextInput.focus();
          nextInput.setSelectionRange(caret, caret);
        }
      });
    }

    main.querySelectorAll('[data-toggle-pick]').forEach(input => input.addEventListener('change', () => {
      togglePick(clip, input.dataset.togglePick);
    }));

    main.querySelectorAll('[data-remove-pick]').forEach(btn => btn.addEventListener('click', () => {
      togglePick(clip, btn.dataset.removePick);
    }));

    main.querySelectorAll('[data-move-up]').forEach(btn => btn.addEventListener('click', () => {
      movePick(clip, btn.dataset.moveUp, -1);
    }));

    main.querySelectorAll('[data-move-down]').forEach(btn => btn.addEventListener('click', () => {
      movePick(clip, btn.dataset.moveDown, 1);
    }));

    main.querySelector('#reset-clip-picks')?.addEventListener('click', () => resetClipPicks(clip));

    main.querySelector('#copy-clip-picks')?.addEventListener('click', async () => {
      const json = JSON.stringify(buildClipExport(clip), null, 2);
      try {
        await navigator.clipboard.writeText(json);
        copyNotice = 'Đã copy JSON slot của ' + clip.id + '.';
      } catch {
        copyNotice = 'Không copy tự động được — hãy dùng nút Tải picks & lệnh lưu.';
      }
      announce(copyNotice);
      render();
    });

    main.querySelector('#download-all-picks')?.addEventListener('click', downloadAllPicks);

    if (tab === 'refs') {
      observeClipWires();
    } else {
      disconnectWireObserver();
    }
  }

  window.addEventListener('hashchange', () => {
    copyNotice = '';
    render();
  });
  window.addEventListener('resize', () => {
    const cur = location.hash.slice(1) || 'clip-01';
    if (cur === 'node-graph') drawNodeWires();
    else if (cur !== 'ref-library' && tab === 'refs') drawClipWires();
  });
  render();
} catch (error) {
  main.textContent = 'Không đọc được checkpoint V2. ' + error.message;
}
