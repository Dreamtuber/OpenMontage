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
  character: '#4c6ef5',
  prop: '#b07d3b',
  location: '#2f855a',
  previs: '#6b46c1',
  audio: '#b83280',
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

const ASSET_PROMPT_BINDINGS = {
  'L-S1': 'Lily Bennett (bakery closing apron over muted polo, dark work trousers and shoes; no olive coat, no visible pendant) — left half binds body proportions and wardrobe; right half binds facial identity.',
  'L-S2': 'Lily Bennett (worn olive winter coat with red stitch at left cuff, dark trousers and boots; pendant hidden) — left half binds body proportions and wardrobe; right half binds facial identity.',
  'L-S3': 'Lily Bennett (charcoal hoodie, olive coat removed; pendant still hidden) — left half binds body proportions and wardrobe; right half binds facial identity.',
  'L-S4': 'Lily Bennett (charcoal hoodie with dull silver crescent pendant visible outside the collar) — left half binds body proportions and wardrobe; right half binds facial identity.',
  'L-T1': 'Close-up reference of Lily’s hands with two wet finger bandages.',
  'L-T2': 'Close-up reference of Lily’s hands with two fresh clean finger bandages.',
  'P-C1': 'Lily’s worn olive winter coat with red stitch detail at the left cuff.',
  'P-C2': 'The same worn olive winter coat held open at shoulder width, red stitch visible at left cuff.',
  'T-S1': 'Thomas Reed (early 60s, worn dark gray winter coat, charcoal scarf, dark trousers, boots, gray knit watch cap) — left half binds body proportions and wardrobe; right half binds facial identity.',
  'T-S2': 'Thomas Reed wearing Lily’s olive winter coat layered over his dark coat, gray knit watch cap — left half binds body proportions and wardrobe; right half binds facial identity.',
  'A-VOICE-01': 'Reference voice and pacing track in natural General American English.',
  'A-AMB-01': 'Winter night wind, bakery oven fan, and street ambience reference.',
  'A-PACE-01': 'Chapter pacing and rhythm audio reference.',
};

function sanitizeDirection(text) {
  return String(text ?? '')
    .replace(/\s+/g, ' ')
    .trim();
}

function buildFinalModelPrompt(clip, assigned) {
  const slotById = Object.fromEntries(assigned.map(s => [s.item.id, s.slot]));
  const hasNora = clip.shots.some(s =>
    (s.dialogue ?? []).some(d => /nora/i.test(d.speaker ?? '')) ||
    (s.performance ?? []).some(p => /nora/i.test(p.speaker ?? ''))
  );
  const phoneClause = hasNora ? ' Keep Nora phone-speaker only.' : '';

  const lines = [
    `US Contemporary Drama, 16:9, snowy Christmas Eve night. Understated natural performance, fine restrained film grain, motivated warm and cool practical lighting. General American English. Exact written dialogue only.${phoneClause} Natural dialogue and room/street ambience, no musical score, no captions or on-screen titles.`,
    '',
    'REFERENCES',
  ];

  for (const { slot, item } of assigned) {
    const binding = ASSET_PROMPT_BINDINGS[item.id] ?? item.note ?? item.label;
    lines.push(`${slot}: ${binding}`);
  }

  lines.push('', 'TIMED SHOTS');

  for (let index = 0; index < clip.shots.length; index++) {
    const s = clip.shots[index];
    const cut = index === 0 ? 'Open.' : 'Hard cut.';
    const activeShotIds = [...new Set([...(s.refs ?? []), ...(s.character_refs ?? [])])];
    const boundSlots = activeShotIds.map(id => slotById[id]).filter(Boolean);
    const slotClause = boundSlots.length ? ` Reference ${boundSlots.join(', ')}.` : '';
    const inlineDialogue = !(s.performance?.length) && (s.dialogue?.length)
      ? ' ' + s.dialogue.map(d => `${d.speaker}: "${d.text}"`).join(' ')
      : '';
    lines.push(
      `[${String(s.start_seconds).padStart(2, '0')}–${String(s.end_seconds).padStart(2, '0')}s] ${cut} ${sanitizeDirection(s.direction)}${slotClause}${inlineDialogue}`
    );

    if (s.character_transition_en) {
      let cueText = s.character_transition_en;
      for (const [assetId, slot] of Object.entries(slotById)) {
        cueText = cueText.replaceAll(assetId, slot);
      }
      lines.push(`  Transition: ${cueText}`);
    }

    for (const beat of (s.performance ?? [])) {
      const spoken = beat.text ? `${beat.speaker}: "${beat.text}"` : 'Listening / silence.';
      const act = beat.en_note ?? '';
      lines.push(
        `  [${beat.start_seconds.toFixed(1).padStart(4, '0')}–${beat.end_seconds.toFixed(1).padStart(4, '0')}s] ${spoken}${act ? ' ' + act : ''}`
      );
    }
  }

  return lines.join('\n');
}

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

const PROMPT_STATE_KEY = 'om_prompt_states_christmas_ch01_v2';

// Synchronous SHA-256 (first 16 hex chars) matching Python hashlib.sha256(...).hexdigest()[:16]
function sha256Hex16(message) {
  const bytes = new TextEncoder().encode(message);
  const K = [
    0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
    0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
    0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
    0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
    0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
    0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
    0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
    0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2,
  ];
  const H = [0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19];
  const bitLen = bytes.length * 8;
  const paddedLen = Math.ceil((bytes.length + 9) / 64) * 64;
  const padded = new Uint8Array(paddedLen);
  padded.set(bytes);
  padded[bytes.length] = 0x80;
  const view = new DataView(padded.buffer);
  view.setUint32(paddedLen - 8, Math.floor(bitLen / 0x100000000), false);
  view.setUint32(paddedLen - 4, bitLen >>> 0, false);

  const W = new Uint32Array(64);
  const rotr = (x, n) => (x >>> n) | (x << (32 - n));
  for (let off = 0; off < paddedLen; off += 64) {
    for (let i = 0; i < 16; i++) W[i] = view.getUint32(off + i * 4, false);
    for (let i = 16; i < 64; i++) {
      const s0 = rotr(W[i - 15], 7) ^ rotr(W[i - 15], 18) ^ (W[i - 15] >>> 3);
      const s1 = rotr(W[i - 2], 17) ^ rotr(W[i - 2], 19) ^ (W[i - 2] >>> 10);
      W[i] = (W[i - 16] + s0 + W[i - 7] + s1) >>> 0;
    }
    let [a, b, c, d, e, f, g, h] = H;
    for (let i = 0; i < 64; i++) {
      const S1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25);
      const ch = (e & f) ^ (~e & g);
      const t1 = (h + S1 + ch + K[i] + W[i]) >>> 0;
      const S0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22);
      const maj = (a & b) ^ (a & c) ^ (b & c);
      const t2 = (S0 + maj) >>> 0;
      h = g; g = f; f = e; e = (d + t1) >>> 0;
      d = c; c = b; b = a; a = (t1 + t2) >>> 0;
    }
    H[0] = (H[0] + a) >>> 0; H[1] = (H[1] + b) >>> 0; H[2] = (H[2] + c) >>> 0; H[3] = (H[3] + d) >>> 0;
    H[4] = (H[4] + e) >>> 0; H[5] = (H[5] + f) >>> 0; H[6] = (H[6] + g) >>> 0; H[7] = (H[7] + h) >>> 0;
  }
  return H.slice(0, 2).map(x => x.toString(16).padStart(8, '0')).join('');
}

function computeRefsHash(assigned) {
  const canonical = assigned
    .map(({ slot, item }) => `${slot}|${item.id}|${item.path ?? ''}`)
    .join('\n');
  return sha256Hex16(canonical);
}

function loadPromptStates() {
  try {
    return JSON.parse(localStorage.getItem(PROMPT_STATE_KEY) || '{}');
  } catch {
    return {};
  }
}

function savePromptStates(states) {
  try {
    localStorage.setItem(PROMPT_STATE_KEY, JSON.stringify(states));
  } catch {
    // ignore storage errors
  }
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
  let poolPage = 1;
  const POOL_PAGE_SIZE = 6;
  let userOverrides = loadOverrides();
  let promptStates = loadPromptStates();
  let copyNotice = '';
  let lastExportCmd = '';
  let wireObserver = null;

  const workspaceEl = document.querySelector('#workspace');
  const toggleSidebarBtn = document.querySelector('#toggle-sidebar');
  if (toggleSidebarBtn && workspaceEl) {
    toggleSidebarBtn.addEventListener('click', () => {
      const collapsed = workspaceEl.classList.toggle('sidebar-collapsed');
      toggleSidebarBtn.setAttribute('aria-expanded', String(!collapsed));
      toggleSidebarBtn.textContent = collapsed ? '☰ Hiện danh sách' : '☰ Ẩn danh sách';
      requestAnimationFrame(() => drawClipWires());
    });
  }

  const lightbox = document.querySelector('#lightbox');
  const lightboxTitle = document.querySelector('#lightbox-title');
  const lightboxBody = document.querySelector('#lightbox-body');
  document.querySelector('#lightbox-close')?.addEventListener('click', () => lightbox?.close());
  lightbox?.addEventListener('click', e => {
    if (e.target === lightbox) lightbox.close();
  });
  function openLightbox(title, src, kind = 'image') {
    if (!lightbox || !lightboxTitle || !lightboxBody) return;
    lightboxTitle.textContent = title;
    lightboxBody.innerHTML = kind === 'video'
      ? `<video controls autoplay playsinline src="${path(src)}"></video>`
      : `<img src="${path(src)}" alt="${escape(title)}">`;
    lightbox.showModal();
  }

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

  function getPromptGateState(clip, assigned) {
    const activeHash = computeRefsHash(assigned);
    const saved = promptStates[clip.id];
    if (saved) {
      const hashesMatch = saved.prompt_refs_hash === activeHash;
      const status = !hashesMatch
        ? 'stale_needs_regen'
        : (saved.approved_by_user ? 'approved' : 'awaiting_user_confirm');
      return {
        status,
        active_refs_hash: activeHash,
        prompt_refs_hash: saved.prompt_refs_hash,
        prompt_text: saved.prompt_text,
        approved_by_user: hashesMatch && Boolean(saved.approved_by_user),
        approved_at: hashesMatch && saved.approved_by_user ? saved.approved_at : null,
      };
    }

    const defaultAssigned = assignSlots(getAgentDefaults(clip));
    const defaultHash = computeRefsHash(defaultAssigned);
    const defaultPrompt = buildFinalModelPrompt(clip, defaultAssigned);
    const hashesMatch = defaultHash === activeHash;
    const fromCheckpoint = clip.prompt_state;
    if (fromCheckpoint && fromCheckpoint.prompt_refs_hash === activeHash) {
      const approved = Boolean(fromCheckpoint.approved_by_user) && fromCheckpoint.status === 'approved';
      return {
        status: approved ? 'approved' : 'awaiting_user_confirm',
        active_refs_hash: activeHash,
        prompt_refs_hash: fromCheckpoint.prompt_refs_hash,
        prompt_text: clip.prompt || defaultPrompt,
        approved_by_user: approved,
        approved_at: fromCheckpoint.approved_at ?? null,
      };
    }

    return {
      status: hashesMatch ? 'approved' : 'stale_needs_regen',
      active_refs_hash: activeHash,
      prompt_refs_hash: defaultHash,
      prompt_text: defaultPrompt,
      approved_by_user: hashesMatch,
      approved_at: null,
    };
  }

  function regeneratePromptForClip(clip) {
    const assigned = assignSlots(getActivePicks(clip));
    const activeHash = computeRefsHash(assigned);
    const freshPrompt = buildFinalModelPrompt(clip, assigned);
    promptStates[clip.id] = {
      prompt_refs_hash: activeHash,
      prompt_text: freshPrompt,
      approved_by_user: false,
      approved_at: null,
    };
    savePromptStates(promptStates);
    copyNotice = 'Đã gen lại Prompt theo node mới — cần bạn xác nhận duyệt (Bước 2) trước khi gửi.';
    announce(copyNotice);
    render();
  }

  function confirmPromptForClip(clip) {
    const assigned = assignSlots(getActivePicks(clip));
    const activeHash = computeRefsHash(assigned);
    const current = promptStates[clip.id];
    if (!current || current.prompt_refs_hash !== activeHash) {
      copyNotice = 'Node đã thay đổi — hãy bấm Gen lại Prompt trước.';
      announce(copyNotice);
      render();
      return;
    }
    current.approved_by_user = true;
    current.approved_at = new Date().toISOString();
    savePromptStates(promptStates);
    copyNotice = 'Đã xác nhận duyệt Prompt mới cho ' + clip.id + ' (mở khóa gửi model).';
    announce(copyNotice);
    render();
  }

  function resetClipPicks(clip) {
    delete userOverrides[clip.id];
    delete promptStates[clip.id];
    saveOverrides(userOverrides);
    savePromptStates(promptStates);
    copyNotice = 'Đã khôi phục mặc định của Agent cho clip này.';
    announce(copyNotice);
    render();
  }

  function buildClipExport(clip) {
    const assigned = assignSlots(getActivePicks(clip));
    const defaults = new Set(getAgentDefaults(clip));
    const counts = countKinds(assigned);
    const drift = getSlotDrift(clip);
    const gate = getPromptGateState(clip, assigned);
    return {
      clip_id: clip.id,
      scene_id: clip.scene_id,
      label: clip.label,
      duration_seconds: clip.duration_seconds,
      selection_source: isModified(clip) ? 'user_edited' : 'agent_default',
      counts,
      prompt_rebind_required: gate.status !== 'approved' || drift.length > 0,
      slot_changes: drift,
      prompt: gate.prompt_text,
      prompt_state: {
        status: gate.status,
        active_refs_hash: gate.active_refs_hash,
        prompt_refs_hash: gate.prompt_refs_hash,
        approved_by_user: gate.approved_by_user,
        approved_at: gate.approved_at,
      },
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
    const color = isAgentDefault ? (CATEGORY_COLORS[item.category] ?? '#4c6ef5') : '#d97706';

    let mediaHtml;
    if (item.path && item.kind === 'video') {
      mediaHtml = `<div class="clip-ref-media"><video controls muted playsinline preload="metadata" src="${path(item.path)}" aria-label="${escape(item.label)}"></video></div>`;
    } else if (item.path && item.kind === 'audio') {
      mediaHtml = `<div class="clip-ref-media" style="aspect-ratio:auto;padding:10px 12px">
        <audio class="audio-mini" controls preload="metadata" src="${path(item.path)}"></audio>
      </div>`;
    } else if (item.path) {
      mediaHtml = `<div class="clip-ref-media">
        <button type="button" class="preview-trigger" data-preview-src="${escape(item.path)}" data-preview-title="${escape(slot + ' · ' + item.id + ' · ' + item.label)}" aria-label="Phóng to ${escape(item.label)}">
          <img loading="lazy" src="${path(item.path)}" alt="${escape(item.label)}">
          <span class="zoom-hint">Phóng to</span>
        </button>
      </div>`;
    } else {
      const parentInfo = item.parentId ? `Phái sinh từ ${item.parentId}` : 'Chưa có file ảnh';
      mediaHtml = `<div class="clip-ref-media" style="aspect-ratio:auto;min-height:84px">
        <div class="clip-ref-missing">
          <strong>${escape(item.id)} · Chưa sinh ảnh</strong>
          <span>${escape(parentInfo)}</span>
        </div>
      </div>`;
    }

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
      ${mediaHtml}
      <div class="clip-ref-node-info">
        <div class="graph-node-title">${escape(item.label)}</div>
        <div class="graph-node-sub">${escape(item.metric || item.role)}</div>
      </div>
      <div class="clip-ref-node-foot">
        <span class="pill ${isAgentDefault ? '' : 'amber'}">${isAgentDefault ? 'Agent chọn' : 'Bạn thêm'}</span>
        <button type="button" class="btn-icon btn-icon-danger" data-remove-pick="${escape(item.id)}" aria-label="Gỡ dây ${escape(item.id)}" title="Gỡ dây">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M3 6h18"/>
            <path d="M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2"/>
            <path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/>
            <path d="M10 11v6"/>
            <path d="M14 11v6"/>
          </svg>
        </button>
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
        <span class="copy-feedback" id="copy-feedback">${escape(copyNotice)}</span>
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
          <p><strong>Khép kín vòng handoff về <code>checkpoint.json</code>:</strong> Chạy lệnh sau để nạp lựa chọn vừa tải vào checkpoint và kiểm tra quota / slot drift:</p>
          <code class="handoff-cmd">${escape(lastExportCmd)}</code>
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
                    const color = isDef ? (CATEGORY_COLORS[item.category] ?? '#4c6ef5') : '#d97706';
                    return `<div class="clip-out-port">
                      <span class="port-dot in" data-single-in="${escape(item.id)}" style="background:${color}"></span>
                      <strong>${escape(slot)}</strong>
                      <span>${escape(item.id)} · ${escape(item.label)}</span>
                    </div>`;
                  }).join('') : '<div class="clip-out-port"><span>Chưa có cổng input</span></div>'}
                </div>
                ${(() => {
                  const gate = getPromptGateState(clip, assigned);
                  const boxClass = gate.status === 'stale_needs_regen'
                    ? ' is-stale'
                    : (gate.status === 'awaiting_user_confirm' ? ' is-unconfirmed' : '');
                  const copyDisabled = gate.status !== 'approved' ? ' disabled' : '';
                  const copyLabel = gate.status === 'stale_needs_regen'
                    ? '🔒 Khóa — cần gen lại'
                    : (gate.status === 'awaiting_user_confirm' ? '🔒 Chờ xác nhận' : 'Copy Prompt');
                  const gateBar = gate.status === 'stale_needs_regen'
                    ? `<div class="prompt-gate-bar stale" role="alert">
                        <span><strong>🔒 Bước 1/2:</strong> Node vừa thay đổi (<code>${escape(gate.active_refs_hash)}</code> ≠ <code>${escape(gate.prompt_refs_hash)}</code>). Đã khóa gửi prompt cũ.</span>
                        <button type="button" class="btn btn-primary btn-ghost" id="regen-node-prompt">↻ Gen lại Prompt theo node mới</button>
                      </div>`
                    : gate.status === 'awaiting_user_confirm'
                      ? `<div class="prompt-gate-bar confirm" role="alert">
                          <span><strong>⚠ Bước 2/2 (bắt buộc):</strong> Đã gen lại Prompt khớp node (<code>${escape(gate.active_refs_hash)}</code>). Kiểm tra rồi xác nhận để mở khóa.</span>
                          <button type="button" class="btn btn-primary btn-ghost" id="confirm-node-prompt">✓ Xác nhận duyệt Prompt mới</button>
                        </div>`
                      : `<div class="prompt-gate-bar approved">
                          <span><strong>✓ Sẵn sàng gửi AI</strong> · Khớp node (<code>${escape(gate.active_refs_hash)}</code>)${gate.approved_at ? ' · Bạn đã xác nhận' : ' · Mặc định Agent'}</span>
                        </div>`;
                  return `<div class="node-prompt-box${boxClass}">
                    <div class="node-prompt-head">
                      <strong>Prompt cuối gửi AI (Seedance 2.5 Flash)</strong>
                      <button type="button" class="btn btn-ghost" id="copy-node-prompt"${copyDisabled}>${copyLabel}</button>
                    </div>
                    ${gateBar}
                    <pre class="node-prompt-pre" id="node-prompt-text">${escape(gate.prompt_text)}</pre>
                  </div>`;
                })()}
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

    const totalPages = Math.max(1, Math.ceil(filteredPool.length / POOL_PAGE_SIZE));
    if (poolPage > totalPages) poolPage = totalPages;
    if (poolPage < 1) poolPage = 1;
    const pageStart = (poolPage - 1) * POOL_PAGE_SIZE;
    const pageItems = filteredPool.slice(pageStart, pageStart + POOL_PAGE_SIZE);

    const poolSection = `<section class="pool-section" aria-label="Kho chọn item tham chiếu">
      <div class="pool-controls">
        <h3>Kho chọn item tham chiếu (${filteredPool.length}/${catalog.length})</h3>
        <input type="search" id="pool-search" class="pool-search" value="${escape(poolQuery)}" placeholder="Tìm theo ID, nhân vật, đạo cụ, audio..." aria-label="Tìm item tham chiếu">
      </div>
      <div class="filter-bar">
        <div class="filter-pills" role="group" aria-label="Lọc kho tham chiếu">
          ${CATEGORIES.map(([key, label]) =>
            `<button type="button" class="filter-btn" data-cat="${key}" aria-pressed="${activeCategory === key}">${label}</button>`
          ).join('')}
        </div>
      </div>
      <div class="pool-scroll-box">
        <div class="pool-grid">
          ${pageItems.length ? pageItems.map(item => {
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
          }).join('') : '<p class="label">Không tìm thấy item nào khớp bộ lọc.</p>'}
        </div>
      </div>
      <div class="pool-pagination">
        <span>Hiển thị ${filteredPool.length ? `${pageStart + 1}–${Math.min(pageStart + POOL_PAGE_SIZE, filteredPool.length)}` : '0'} / ${filteredPool.length} mục</span>
        <div class="pool-page-btns">
          <button type="button" class="btn btn-ghost" id="pool-prev"${poolPage <= 1 ? ' disabled' : ''}>← Trước</button>
          <span>Trang ${poolPage} / ${totalPages}</span>
          <button type="button" class="btn btn-ghost" id="pool-next"${poolPage >= totalPages ? ' disabled' : ''}>Sau →</button>
        </div>
      </div>
    </section>`;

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

    return pickerBar + driftBanner + missingBanner + handoffBanner + nodeGraphSection + poolSection + rulesSection;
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
      promptStates = {};
      saveOverrides(userOverrides);
      savePromptStates(promptStates);
      copyNotice = 'Đã khôi phục toàn bộ về mặc định của Agent.';
      announce(copyNotice);
      render();
    });

    main.querySelectorAll('[data-preview-src]').forEach(btn => btn.addEventListener('click', () => {
      openLightbox(btn.dataset.previewTitle || 'Preview', btn.dataset.previewSrc, 'image');
    }));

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

  function renderSidebar(currentHash) {
    const isLib = currentHash === 'ref-library';
    globalNav.innerHTML = `<a class="clip-link" href="#ref-library"${isLib ? ' aria-current="page"' : ''}>
      <span>Kho Reference AI</span>
      <small>Ma trận ${catalog.length} item × ${data.clips.length} clip</small>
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
    const rawId = location.hash.slice(1);
    const id = (!rawId || rawId === 'node-graph') ? 'clip-01' : rawId;
    renderSidebar(id);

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
      poolPage = 1;
      render();
    }));

    main.querySelector('#pool-prev')?.addEventListener('click', () => {
      poolPage = Math.max(1, poolPage - 1);
      render();
    });

    main.querySelector('#pool-next')?.addEventListener('click', () => {
      poolPage += 1;
      render();
    });

    const searchInput = main.querySelector('#pool-search');
    if (searchInput) {
      searchInput.addEventListener('input', e => {
        poolQuery = e.target.value;
        poolPage = 1;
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
    main.querySelector('#regen-node-prompt')?.addEventListener('click', () => regeneratePromptForClip(clip));
    main.querySelector('#confirm-node-prompt')?.addEventListener('click', () => confirmPromptForClip(clip));

    function flashCopyFeedback(btn, okText, noticeText) {
      const fb = main.querySelector('#copy-feedback');
      if (fb) fb.textContent = noticeText;
      announce(noticeText);
      if (btn) {
        const orig = btn.dataset.origLabel || btn.textContent;
        btn.dataset.origLabel = orig;
        btn.textContent = okText;
        clearTimeout(btn._copyTimer);
        btn._copyTimer = setTimeout(() => { btn.textContent = orig; }, 1800);
      }
    }

    main.querySelector('#copy-clip-picks')?.addEventListener('click', async e => {
      const btn = e.currentTarget;
      const json = JSON.stringify(buildClipExport(clip), null, 2);
      try {
        await navigator.clipboard.writeText(json);
        flashCopyFeedback(btn, '✓ Đã copy JSON', 'Đã copy JSON slot của ' + clip.id + '.');
      } catch {
        flashCopyFeedback(btn, 'Copy thất bại', 'Không copy tự động được — hãy dùng nút Tải picks & lệnh lưu.');
      }
    });

    main.querySelectorAll('[data-preview-src]').forEach(btn => btn.addEventListener('click', () => {
      openLightbox(btn.dataset.previewTitle || 'Preview', btn.dataset.previewSrc, 'image');
    }));

    main.querySelector('#copy-node-prompt')?.addEventListener('click', async e => {
      const btn = e.currentTarget;
      const promptText = main.querySelector('#node-prompt-text')?.textContent ?? '';
      try {
        await navigator.clipboard.writeText(promptText);
        flashCopyFeedback(btn, '✓ Đã copy', 'Đã copy Prompt cuối gửi AI của ' + clip.id + '.');
      } catch {
        flashCopyFeedback(btn, 'Copy thất bại', 'Không copy tự động được — hãy bôi đen trong khung Prompt.');
      }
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
    if (cur !== 'ref-library' && tab === 'refs') drawClipWires();
  });
  render();
} catch (error) {
  main.textContent = 'Không đọc được checkpoint V2. ' + error.message;
}
