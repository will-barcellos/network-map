/* ====================================================================== *
 *  01 - dados, estado, utilitarios, layout e caminhos
 * ====================================================================== */
const DATA = JSON.parse(document.getElementById('topology-data').textContent);
const NS = 'http://www.w3.org/2000/svg';
const $ = (s, r) => (r || document).querySelector(s);
const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
function svgEl(tag, attrs, parent) {
  const e = document.createElementNS(NS, tag);
  if (attrs) for (const k in attrs) if (attrs[k] !== undefined && attrs[k] !== null) e.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(e);
  return e;
}
function svgText(parent, x, y, str, o) {
  o = o || {};
  const t = svgEl('text', {
    x, y, 'font-size': o.size || 10, 'font-weight': o.weight || 400,
    fill: o.fill || pal().t.title, 'text-anchor': o.anchor || 'start',
    'font-family': o.mono ? 'ui-monospace, "SF Mono", Menlo, Consolas, monospace' : 'inherit',
  }, parent);
  if (o.ls) t.setAttribute('letter-spacing', o.ls);
  if (o.opacity != null) t.setAttribute('opacity', o.opacity);
  t.textContent = str;
  return t;
}
function trunc(s, maxW, fs) {
  s = String(s == null ? '' : s);
  const max = Math.max(3, Math.floor(maxW / (fs * 0.56)));
  return s.length > max ? s.slice(0, max - 1) + '…' : s;
}
const fmtTime = iso => { try { return new Date(iso).toLocaleString('pt-BR'); } catch (e) { return iso; } };

/* ---------- indices ---------- */
const nodesById = new Map(DATA.nodes.map(n => [n.id, n]));
const groupsById = new Map(DATA.groups.map(g => [g.id, g]));
const clusters = DATA.clusters;
const clustersById = new Map(clusters.map(c => [c.id, c]));
const clusterByPeer = new Map(clusters.map(c => [c.peer, c]));
const idByShort = {};
DATA.nodes.forEach(n => { idByShort[n.short] = n.id; });
const EXT_NODES = DATA.nodes.filter(n => n.type === 'external');
const EXT_CLUSTER = 'CLUSTER:EXTERNOS';
const EDD_CLUSTER = 'CLUSTER:EDD';
const EDD_IDS = new Set(DATA.nodes.filter(n => n.edd).map(n => n.id));
const LATEST = DATA.meta.collected_at || '';
function isStaleId(id) {
  if (!LATEST) return false;
  if (id === EDD_CLUSTER) return EDD_IDS.size > 0 && Array.from(EDD_IDS).every(x => isStaleId(x));
  if (id === EXT_CLUSTER) return EXT_NODES.length > 0 && EXT_NODES.every(n => isStaleId(n.id));
  const n = nodesById.get(id);
  if (n) return n.last_seen !== LATEST;
  const g = groupsById.get(id);
  if (g) return g.last_seen !== LATEST;
  const c = clustersById.get(id);
  if (c) return c.last_seen !== LATEST;
  return false;
}
const nid = short => idByShort[short];
const PE01 = nid('PE01'), M13 = nid('M13'), Q9 = nid('Q9'), F13 = nid('F13');
const SWFARM = nid('SW-FARM'), FGT100 = nid('FortiGate-100F');
const shortOf = id => {
  if (nodesById.has(id)) return nodesById.get(id).short;
  if (groupsById.has(id)) return id;
  if (clustersById.has(id)) return clustersById.get(id).short;
  if (id === EXT_CLUSTER) return 'Externos';
  if (id === EDD_CLUSTER) return 'EDD';
  return id;
};
const fullNameOf = id => {
  const n = nodesById.get(id);
  if (n) return n.name && n.name !== n.short ? n.name : '';
  if (groupsById.has(id)) return groupsById.get(id).model + ' · ' + groupsById.get(id).uplinks.map(u => u.peer_port).join(' + ');
  if (clustersById.has(id)) return clustersById.get(id).peer_short + ' · ' + clustersById.get(id).ports + ' portas';
  if (id === EXT_CLUSTER) return EXT_NODES.length + ' pares L2 vistos só pelo PE01';
  return '';
};

/* ---------- nomes visiveis (De -> Para), apenas apresentacao ---------- */
const HOSTNAME_KEY = 'fabricmap-hostnames';
function loadHostAliases() {
  try {
    const raw = JSON.parse(localStorage.getItem(HOSTNAME_KEY) || '{}');
    const out = {};
    if (raw && typeof raw === 'object' && !Array.isArray(raw)) {
      Object.keys(raw).forEach(id => {
        const n = nodesById.get(id);
        const v = typeof raw[id] === 'string' ? raw[id].trim() : '';
        if (n && v && v !== n.short) out[id] = v.slice(0, 60);
      });
    }
    return out;
  } catch (e) { return {}; }
}
let hostAliases = loadHostAliases();
function aliasOf(id) { return hostAliases[id] || ''; }
function dispName(id) { return hostAliases[id] || shortOf(id); }
function saveHostAliases() {
  try {
    if (Object.keys(hostAliases).length) localStorage.setItem(HOSTNAME_KEY, JSON.stringify(hostAliases));
    else localStorage.removeItem(HOSTNAME_KEY);
    return true;
  } catch (e) { return false; }
}
function setHostAlias(id, value) {
  const n = nodesById.get(id);
  if (!n) return false;
  const v = String(value == null ? '' : value).trim();
  if (!v || v === n.short) delete hostAliases[id];
  else hostAliases[id] = v.slice(0, 60);
  return saveHostAliases();
}

/* ---------- paletas (claro / escuro) ---------- */
const PAL = {
  light: {
    vendor: {
      Huawei: { bg: '#E3F2FD', bd: '#1565C0' }, HPE: { bg: '#E8F5E9', bd: '#2E7D32' },
      Datacom: { bg: '#F3E5F5', bd: '#6A1B9A' }, Fortinet: { bg: '#FFEBEE', bd: '#C62828' },
      MikroTik: { bg: '#FFF3E0', bd: '#E65100' }, Dell: { bg: '#E8EAF6', bd: '#283593' },
    },
    unknown: { bg: '#FFFFFF', bd: '#6B7280' },
    layer: {
      border: { bg: '#F5F3FF', bd: '#7C3AED' }, spine: { bg: '#EFF6FF', bd: '#2563EB' },
      leaf: { bg: '#ECFDF5', bd: '#059669' }, external: { bg: '#F9FAFB', bd: '#6B7280' },
      endpoint: { bg: '#FFFBEB', bd: '#D97706' },
    },
    sub: {
      nic: { bg: '#FFF8E1', bd: '#F59E0B' }, dcbx: { bg: '#ECEFF1', bd: '#546E7A' },
      emulex: { bg: '#E8EAF6', bd: '#3949AB' }, alom: { bg: '#FCE4EC', bd: '#AD1457' },
      ap: { bg: '#F5F5F5', bd: '#616161' },
    },
    nicM: {
      m225p: { bg: '#FFF8E1', bd: '#F59E0B' }, bcm: { bg: '#E0F7FA', bd: '#00838F' },
      p225p: { bg: '#F1F8E9', bd: '#558B2F' },
    },
    cluster: { bg: '#FFFBEB', bd: '#D97706' },
    clusterLayer: { bg: '#FFFBEB', bd: '#B45309' },
    extCluster: { bg: '#F9FAFB', bd: '#6B7280' },
    t: {
      title: '#0F172A', role: '#6B7280', sub: '#374151', third: '#4B5563', thirdMono: '#1F2937', muted: '#9CA3AF',
      cTitle: '#78350F', c1: '#374151', c2: '#6B7280', link: '#B45309',
      ext1: '#374151', ext2: '#4B5563', ext3: '#6B7280',
      frameTitle: '#92400E', frameTail: '#B45309',
    },
    edge: {
      l2: '#94A3B8', l2ok: '#475569', cluster: '#94A3B8', group: '#CBD5E1',
      path: '#F59E0B', sel: '#2563EB', start: '#16A34A', end: '#DC2626', mid: '#D97706',
    },
    label: {
      bg: '#FFFFFF', bgOp: 0.94, bd: '#E2E8F0', text: '#374151',
      pathText: '#B45309', pathBd: '#F59E0B', subif: '#1D4ED8',
    },
    irf: { bg: '#EEF2FF', bd: '#C7D2FE', text: '#4338CA' },
    frame: { fill: '#FFFDF7', fillOp: 0.75, stroke: '#F59E0B', strokeOp: 0.6 },
  },
  dark: {
    vendor: {
      Huawei: { bg: '#0F2946', bd: '#4B8DF8' }, HPE: { bg: '#0D2A1D', bd: '#2FBF71' },
      Datacom: { bg: '#261743', bd: '#A970FF' }, Fortinet: { bg: '#34151B', bd: '#F0595F' },
      MikroTik: { bg: '#33200C', bd: '#F97B2E' }, Dell: { bg: '#171F45', bd: '#7C86F5' },
    },
    unknown: { bg: '#131D33', bd: '#64748B' },
    layer: {
      border: { bg: '#211A3D', bd: '#A78BFA' }, spine: { bg: '#10264A', bd: '#60A5FA' },
      leaf: { bg: '#0B2B23', bd: '#34D399' }, external: { bg: '#131D33', bd: '#64748B' },
      endpoint: { bg: '#2B1F09', bd: '#F59E0B' },
    },
    sub: {
      nic: { bg: '#2B1F09', bd: '#F59E0B' }, dcbx: { bg: '#1B2537', bd: '#94A3B8' },
      emulex: { bg: '#1B2047', bd: '#818CF8' }, alom: { bg: '#2E1322', bd: '#F472B6' },
      ap: { bg: '#1A2333', bd: '#94A3B8' },
    },
    nicM: {
      m225p: { bg: '#2E2208', bd: '#FBBF24' }, bcm: { bg: '#0A2A30', bd: '#22D3EE' },
      p225p: { bg: '#16290F', bd: '#A3E635' },
    },
    cluster: { bg: '#241B0B', bd: '#F59E0B' },
    clusterLayer: { bg: '#241B0B', bd: '#FBBF24' },
    extCluster: { bg: '#111A2D', bd: '#64748B' },
    t: {
      title: '#F1F5F9', role: '#94A3B8', sub: '#CBD5E1', third: '#94A3B8', thirdMono: '#CBD5E1', muted: '#64748B',
      cTitle: '#FDE68A', c1: '#E2E8F0', c2: '#94A3B8', link: '#FBBF24',
      ext1: '#E2E8F0', ext2: '#CBD5E1', ext3: '#94A3B8',
      frameTitle: '#FCD34D', frameTail: '#FBBF24',
    },
    edge: {
      l2: '#64748B', l2ok: '#A9B8CE', cluster: '#64748B', group: '#31415E',
      path: '#FBBF24', sel: '#60A5FA', start: '#22C55E', end: '#F87171', mid: '#FBBF24',
    },
    label: {
      bg: '#0E1A30', bgOp: 0.97, bd: '#263650', text: '#CBD5E1',
      pathText: '#FDE68A', pathBd: '#F59E0B', subif: '#93C5FD',
    },
    irf: { bg: '#1E1B4B', bd: '#4338CA', text: '#C7D2FE' },
    frame: { fill: '#F59E0B', fillOp: 0.055, stroke: '#F59E0B', strokeOp: 0.5 },
  },
};
let currentTheme = 'light';
function pal() { return PAL[currentTheme] || PAL.light; }

const KIND_LABEL = { switch: 'Switch', router: 'Roteador', firewall: 'Firewall', unknown: 'Dispositivo', ap: 'AP' };
function kindLabel(n) {
  if (!n) return '';
  if (n.type === 'external') return 'Externo';
  return KIND_LABEL[n.kind] || (n.kind ? n.kind : 'Dispositivo');
}
const shortModel = m => String(m || '').replace(/^Broadcom\s+/, '');
function vendorStyle(n) { const P = pal(); return P.vendor[n && n.vendor] || P.unknown; }
function groupStyle(g) {
  const P = pal();
  if (g.subtype === 'nic') {
    if (/M225p/i.test(g.model)) return P.nicM.m225p;
    if (/BCM57412/i.test(g.model)) return P.nicM.bcm;
    if (/P225p/i.test(g.model)) return P.nicM.p225p;
  }
  return P.sub[g.subtype] || P.unknown;
}
function groupModel(g) {
  if (g.subtype === 'nic') return shortModel(g.model) || 'NIC';
  if (!g.model || g.model === 'Unknown') return g.subtype_label;
  return g.model;
}
function groupTag(g) {
  if (g.subtype === 'nic') return g.dual ? 'dual-port' : '1 porta';
  if (g.subtype === 'alom') return g.ports + ' portas';
  return g.subtype_label;
}
function nodeColors(id) {
  const P = pal();
  if (groupsById.has(id)) return groupStyle(groupsById.get(id));
  if (id === EDD_CLUSTER) return P.cluster;
  if (clustersById.has(id) || id === EXT_CLUSTER) {
    if (id === EXT_CLUSTER) return P.extCluster;
    return P.cluster;
  }
  const n = nodesById.get(id);
  if (!n) return P.unknown;
  if (n.type === 'external') return P.unknown;
  return vendorStyle(n);
}

/* ---------- estado ---------- */
const state = {
  theme: 'light',            // light | dark
  mode: 'overview',          // overview | paths | filters
  layout: 'fabric',          // fabric | force
  endpoints: 'grouped',      // grouped | expanded | hidden
  externos: 'nodes',         // nodes | collapsed | hidden
  edd: 'grouped',            // grouped | expanded | hidden
  showOneSided: true,
  showEdgeLabels: true,
  onlyLatest: false,         // mostra somente o que foi visto na ultima coleta
  selected: null,            // { type: 'node'|'edge'|'cluster', id }
  path: null,                // { from, to, paths: [...], idx }
  pathDraft: { from: '', to: '' },
  pathField: 'from',
  drawer: null,
  legendCollapsed: true,
  searchHits: null,
};

/* ---------- posicoes / view ---------- */
const pos = new Map();
let view = { x: 0, y: 0, k: 1 };
let W = 0, H = 0;
const svg = $('#graph');
const stage = $('#stage');
const viewport = $('#viewport');
const edgeLayer = $('#edgeLayer');
const nodeLayer = $('#nodeLayer');
const frameLayer = svgEl('g', { id: 'frameLayer' });
viewport.insertBefore(frameLayer, nodeLayer);

function nodeSize(id) {
  if (groupsById.has(id)) return { w: 126, h: 50 };
  if (id === EXT_CLUSTER) return { w: 156, h: 54 };
  if (id === EDD_CLUSTER) return { w: 196, h: 62 };
  if (clustersById.has(id)) return { w: 196, h: 62 };
  const n = nodesById.get(id);
  if (n && n.type === 'external') return { w: 136, h: 50 };
  return { w: 150, h: 64 };
}

function isVisible(id) {
  if (state.onlyLatest && isStaleId(id)) return false;
  if (id === EDD_CLUSTER) return state.edd === 'grouped';
  if (clustersById.has(id)) return state.endpoints === 'grouped';
  if (groupsById.has(id)) return state.endpoints === 'expanded';
  if (id === EXT_CLUSTER) return state.externos === 'collapsed';
  const n = nodesById.get(id);
  if (!n) return false;
  if (n.edd) return state.edd === 'expanded';
  if (n.type === 'external') return state.externos === 'nodes';
  return true;
}

function visibleNodeIds() {
  const out = [];
  for (const n of DATA.nodes) if (isVisible(n.id)) out.push(n.id);
  if (state.externos === 'collapsed') out.push(EXT_CLUSTER);
  if (state.edd === 'grouped') out.push(EDD_CLUSTER);
  if (state.endpoints === 'grouped') clusters.forEach(c => out.push(c.id));
  if (state.endpoints === 'expanded') DATA.groups.forEach(g => out.push(g.id));
  return out;
}
function isEdgeVisible(e) {
  if (state.onlyLatest) {
    if (LATEST && e.last_seen !== LATEST) return false;
    if (isStaleId(e.a) || isStaleId(e.b)) return false;
  }
  const ae = nodesById.get(e.a), be = nodesById.get(e.b);
  if ((ae && ae.type === 'external') || (be && be.type === 'external')) return state.externos === 'nodes';
  if (!isVisible(e.a) || !isVisible(e.b)) return false;
  if (!state.showOneSided && !e.confirmed) return false;
  return true;
}

/* ---------- layout inicial apenas visual (sem camadas) ---------- */
function fabricPositions() {
  const P = {};
  const S = 1.35; // espacamento geral do layout Organizado
  const put = (short, x, y) => { const id = idByShort[short]; if (id) P[id] = { x: x * S, y: y * S }; };
  // rede principal: coordenadas comuns aos modos agrupado e expandido
  put('T28-DM4100', 500, 75); put('EDGE01-A', 700, 75); put('EDGE02-B', 900, 75);
  put('FGT200F-MASTER', 1120, 75); put('FGT200F-SLAVE', 1320, 75);
  put('M13', 430, 230); put('PE01', 870, 230);
  put('Q13', 120, 400); put('F13', 290, 400); put('SW5520', 460, 400); put('Q9', 630, 400);
  put('T28', 820, 400); put('T25', 990, 400); put('P01', 1160, 400);
  put('Q12', 120, 525); put('SW-FARM', 290, 525); put('FortiGate-100F', 460, 525);
  put('sw01.jve.w8telecom', 630, 525); put('SWAG-JVE45', 800, 525);
  put('FW-FORTIGATE-VPN', 970, 525); put('sw-core-jve_dc-avato', 1140, 525);
  put('Q02-01', 1310, 525); put('Q02-02', 1480, 525);
  put('ARUBA-STK-DC', 190, 650); put('AVT-DC-BECOMEX-JVE', 520, 650);
  put('T28-A2', 820, 650); put('T25-B2', 990, 650); put('T25-DM4100', 1160, 650);
  put('J02', 1330, 650); put('FORTIGATE_A', 1500, 650); put('FORTIGATE_B', 1670, 650);
  put('J11', 820, 780); put('CTSVS0003M', 990, 780);
  const exCols = [1140, 1308], exRows = [182, 250, 318];
  EXT_NODES.forEach((n, i) => {
    P[n.id] = { x: exCols[Math.floor(i / 3)] * S, y: exRows[i % 3] * S };
  });
  P[EXT_CLUSTER] = { x: 1224 * S, y: 250 * S };

  let maxY = 780 * S;
  // demais equipamentos (ex.: switches EDD) em grade abaixo da rede principal
  const rest = DATA.nodes.filter(n => !P[n.id] && isVisible(n.id));
  const COLS = 12, DX = 220, DY = 116, START_X = 120, START_Y = 920 * S;
  rest.forEach((n, i) => {
    const x = START_X + (i % COLS) * DX;
    const y = START_Y + Math.floor(i / COLS) * DY;
    P[n.id] = { x, y };
    maxY = Math.max(maxY, y);
  });

  const GX = 178, GY = 94; // espacamento entre cartoes de endpoint
  if (state.endpoints === 'expanded') {
    // blocos de grupos por peer abaixo da grade de equipamentos
    let cx = 120, cy = maxY + 180, rowH = 0;
    const MAX_W = 2600;
    clusters.forEach(c => {
      const gs = DATA.groups.filter(g => g.cluster === c.id);
      if (!gs.length) return;
      const n = gs.length;
      const cols = n >= 12 ? 7 : (n >= 5 ? Math.min(n, 6) : Math.max(1, n));
      const rows = Math.ceil(n / cols);
      const w = (cols - 1) * GX + 126;
      const h = (rows - 1) * GY + 50;
      if (cx + w > MAX_W && cx > 120) { cx = 120; cy += rowH + 140; rowH = 0; }
      gs.forEach((g, i) => {
        P[g.id] = { x: cx + (i % cols) * GX, y: cy + Math.floor(i / cols) * GY };
      });
      cx += w + 130;
      rowH = Math.max(rowH, h);
    });
    DATA.groups.forEach((g, i) => {
      if (!P[g.id]) P[g.id] = { x: 120 + (i % 7) * GX, y: cy + rowH + 140 + Math.floor(i / 7) * GY };
    });
    if (state.edd === 'grouped') P[EDD_CLUSTER] = { x: 1900, y: maxY };
  } else {
    let ci = 0;
    clusters.forEach(c => {
      if (P[c.id]) return;
      P[c.id] = { x: 160 + ci * 300, y: maxY + 180 };
      ci++;
    });
    if (state.edd === 'grouped') P[EDD_CLUSTER] = { x: 160 + ci * 300, y: maxY + 180 };
  }
  return P;
}

/* ---------- frames (modo endpoints individuais, layout fabric) ---------- */
const frames = new Map();
function computeFrames() {
  frames.clear();
  if (state.layout !== 'fabric' || state.endpoints !== 'expanded') return;
  for (const c of clusters) {
    const gs = DATA.groups.filter(g => g.cluster === c.id && pos.has(g.id));
    if (!gs.length) continue;
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    gs.forEach(g => {
      const p = pos.get(g.id), s = nodeSize(g.id);
      minX = Math.min(minX, p.x - s.w / 2); maxX = Math.max(maxX, p.x + s.w / 2);
      minY = Math.min(minY, p.y - s.h / 2); maxY = Math.max(maxY, p.y + s.h / 2);
    });
    const pad = 12, headH = 26;
    const f = {
      x: minX - pad, y: minY - pad - headH, w: (maxX - minX) + 2 * pad,
      h: (maxY - minY) + 2 * pad + headH, headH, data: c,
    };
    const peer = pos.get(c.peer);
    const ax = peer ? peer.x : f.x + f.w / 2;
    f.anchorX = Math.min(Math.max(ax, f.x + 70), f.x + f.w - 70);
    frames.set(c.id, f);
  }
}

/* ---------- grafo fisico (para caminhos) ---------- */
const CORE_ADJ = new Map();
DATA.nodes.forEach(n => CORE_ADJ.set(n.id, []));
DATA.edges.forEach(e => {
  if (!CORE_ADJ.has(e.a) || !CORE_ADJ.has(e.b)) return;
  CORE_ADJ.get(e.a).push({ to: e.b, edge: e });
  CORE_ADJ.get(e.b).push({ to: e.a, edge: e });
});

function resolveEndpoint(id) {
  const g = groupsById.get(id);
  if (g) return { kind: 'group', id: g.id, peer: g.peer, g };
  return { kind: 'node', id, peer: id };
}

function computePaths(fromId, toId) {
  if (!fromId || !toId || fromId === toId) return null;
  const src = resolveEndpoint(fromId), dst = resolveEndpoint(toId);
  if (!CORE_ADJ.has(src.peer) || !CORE_ADJ.has(dst.peer)) return null;
  const s = src.peer, t = dst.peer;
  const dist = new Map([[s, 0]]), q = [s];
  for (let i = 0; i < q.length; i++) {
    const u = q[i];
    for (const nb of CORE_ADJ.get(u)) if (!dist.has(nb.to)) { dist.set(nb.to, dist.get(u) + 1); q.push(nb.to); }
  }
  if (!dist.has(t)) return null;
  const core = [];
  const LIMIT = 8;
  (function dfs(u, acc) {
    if (core.length >= LIMIT) return;
    if (u === s) { core.push(acc.slice().reverse()); return; }
    for (const nb of CORE_ADJ.get(u)) {
      if (dist.has(nb.to) && dist.get(nb.to) === dist.get(u) - 1) {
        acc.push({ from: nb.to, to: u, edge: nb.edge });
        dfs(nb.to, acc);
        acc.pop();
        if (core.length >= LIMIT) return;
      }
    }
  })(t, []);
  return core.map(ce => {
    const hops = [], nodeIds = new Set([s, t]), edgeKeys = [];
    let linksCount = 0;
    if (src.kind === 'group') {
      hops.push({ endpoint: true, side: 'from', groupId: src.id, from: src.id, to: src.peer });
      nodeIds.add(src.id); linksCount += src.g.ports;
    }
    for (const h of ce) {
      hops.push({ core: true, edgeKey: 'l2:' + h.edge.id, edge: h.edge, from: h.from, to: h.to });
      nodeIds.add(h.from); nodeIds.add(h.to); edgeKeys.push('l2:' + h.edge.id); linksCount += h.edge.n;
    }
    if (dst.kind === 'group') {
      hops.push({ endpoint: true, side: 'to', groupId: dst.id, from: dst.peer, to: dst.id });
      nodeIds.add(dst.id); linksCount += dst.g.ports;
    }
    return { hops, nodeIds: Array.from(nodeIds), edgeKeys, linksCount };
  });
}
