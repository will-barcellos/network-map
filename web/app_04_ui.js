/* ====================================================================== *
 *  04 - chrome, barras de contexto, busca, tabelas, legenda e init
 * ====================================================================== */
let barMode = null;
let SEARCH_INDEX = [];
state.searchResults = [];
state.searchIdx = -1;

function updateHint() {
  const el = $('#hint'); if (!el) return;
  const msgs = {
    overview: 'Arraste nós · roda para zoom · clique em nó ou enlace para detalhes · duplo clique no fundo ajusta à tela',
    paths: 'Escolha DE e PARA ou clique nos nós (preenche DE → PARA) · Limpar remove o caminho',
    filters: 'Filtros alteram só a visualização · layout Força reorganiza os nós (arraste para ajustar)',
  };
  el.textContent = msgs[state.mode] || '';
}
function updateNav() {
  const active = state.drawer || 'graph';
  $$('.navlink').forEach(b => b.classList.toggle('active', b.dataset.nav === active));
}
function updateChrome() {
  $$('.seg[data-mode]').forEach(b => b.classList.toggle('active', b.dataset.mode === state.mode));
  $$('.seg[data-layout]').forEach(b => b.classList.toggle('active', b.dataset.layout === state.layout));
  $$('[data-endpoints]').forEach(b => b.classList.toggle('active', b.dataset.endpoints === state.endpoints));
  $$('[data-externos]').forEach(b => b.classList.toggle('active', b.dataset.externos === state.externos));
  $$('[data-edd]').forEach(b => b.classList.toggle('active', b.dataset.edd === state.edd));
  const cb = $('#chkOneSided'); if (cb) cb.checked = state.showOneSided;
  const cl = $('#chkLabels'); if (cl) cl.checked = state.showEdgeLabels;
  const ol = $('#chkOnlyLatest'); if (ol) ol.checked = state.onlyLatest;
  const bar = $('#contextbar');
  if (state.mode === 'overview') {
    bar.classList.add('hidden'); bar.innerHTML = ''; barMode = null;
  } else if (state.mode === 'paths') {
    bar.classList.remove('hidden');
    if (barMode !== 'paths') { barMode = 'paths'; renderPathsBar(); }
    syncPathSelects();
  } else if (state.mode === 'filters') {
    bar.classList.remove('hidden');
    if (barMode !== 'filters') { barMode = 'filters'; renderFiltersBar(); }
  }
  updateNav();
  updateHint();
}

/* ---------- modos / setters ---------- */
function setMode(mode) {
  state.mode = mode;
  if (mode === 'paths' && state.drawer) closeDrawer();
  updateChrome();
  render();
  renderPanel();
}
function setLayout(layout) {
  state.layout = layout;
  relayout();
  updateChrome();
}
function setEndpoints(v) {
  if (state.endpoints === v) return;
  state.endpoints = v;
  relayout();
  updateChrome();
}
function setExternos(v) {
  if (state.externos === v) return;
  state.externos = v;
  relayout();
  updateChrome();
}
function setEdd(v) {
  if (state.edd === v) return;
  state.edd = v;
  relayout();
  updateChrome();
}

/* ---------- barra de caminhos ---------- */
function pathOptionsHtml() {
  const opt = (id, sel) => `<option value="${esc(id)}"${sel ? ' selected' : ''}>${esc(dispName(id))}</option>`;
  let h = '<option value="">Selecione…</option><optgroup label="Dispositivos e externos">';
  for (const n of DATA.nodes) h += opt(n.id, false);
  h += '</optgroup>';
  for (const c of clusters) {
    const gs = DATA.groups.filter(g => g.cluster === c.id);
    const peerName = dispName(c.peer);
    h += `<optgroup label="${esc(c.is_srv ? 'Endpoints no ' + peerName + ' (SRV)' : 'Endpoints no ' + peerName + ' (EP)')}">`;
    for (const g of gs) h += opt(g.id, false);
    h += '</optgroup>';
  }
  return h;
}
function renderPathsBar() {
  const bar = $('#contextbar');
  bar.innerHTML =
    '<div class="ctx-group">' +
      '<span class="ctx-label">DE</span><select class="ctx" id="pathFrom" aria-label="Origem"></select>' +
      '<button class="ctxbtn icon swapbtn" id="pathSwap" title="Inverter origem e destino" aria-label="Inverter origem e destino">⇄</button>' +
      '<span class="ctx-label">PARA</span><select class="ctx" id="pathTo" aria-label="Destino"></select>' +
      '<button class="ctxbtn primary" id="pathBuild">Traçar caminho</button>' +
      '<button class="ctxbtn" id="pathClear">Limpar</button>' +
    '</div>' +
    '<div class="ctx-hint">Menor número de saltos L2 entre pares. Clique em um nó do grafo para preencher o campo destacado (DE → PARA). Destinos podem ser dispositivos, externos ou grupos SRV/EP.</div>';
  const opts = pathOptionsHtml();
  $('#pathFrom').innerHTML = opts; $('#pathTo').innerHTML = opts;
  $('#pathFrom').addEventListener('change', e => { state.pathDraft.from = e.target.value; afterDraftChange(); });
  $('#pathTo').addEventListener('change', e => { state.pathDraft.to = e.target.value; afterDraftChange(); });
  $('#pathFrom').addEventListener('focus', () => { state.pathField = 'from'; syncPathSelects(); });
  $('#pathTo').addEventListener('focus', () => { state.pathField = 'to'; syncPathSelects(); });
  $('#pathSwap').addEventListener('click', () => {
    const t = state.pathDraft.from; state.pathDraft.from = state.pathDraft.to; state.pathDraft.to = t;
    syncPathSelects(); if (state.pathDraft.from && state.pathDraft.to) buildPath(); else updateChrome();
  });
  $('#pathBuild').addEventListener('click', () => buildPath());
  $('#pathClear').addEventListener('click', () => {
    state.pathDraft = { from: '', to: '' }; state.path = null; state.pathField = 'from';
    if (state.mode === 'paths') renderPathsBar();
    render(); renderPanel(); updateChrome();
  });
  syncPathSelects();
}
function syncPathSelects() {
  const pf = $('#pathFrom'), pt = $('#pathTo');
  if (!pf || !pt) return;
  pf.value = state.pathDraft.from || '';
  pt.value = state.pathDraft.to || '';
  const armed = state.mode === 'paths' ? state.pathField : null;
  pf.classList.toggle('armed', armed === 'from');
  pt.classList.toggle('armed', armed === 'to');
  const sw = $('#pathSwap'); // botao de inverter nao deve ficar "armado"
}
function afterDraftChange() {
  syncPathSelects();
  if (state.pathDraft.from && state.pathDraft.to) {
    if (state.pathDraft.from === state.pathDraft.to) showToast('Origem e destino são o mesmo ponto.');
    else buildPath();
  } else updateChrome();
}
function assignPathField(id) {
  if (id === EXT_CLUSTER || id === EDD_CLUSTER) return;
  const c = clustersById.get(id);
  if (c) id = c.peer; // cartão agrupado representa o switch peer no modo Caminho
  if (state.pathField === 'from') { state.pathDraft.from = id; state.pathField = 'to'; }
  else { state.pathDraft.to = id; state.pathField = 'from'; }
  syncPathSelects();
  if (state.pathDraft.from && state.pathDraft.to) {
    if (state.pathDraft.from === state.pathDraft.to) { showToast('Origem e destino são o mesmo ponto.'); state.pathField = 'to'; syncPathSelects(); }
    else buildPath();
  } else updateChrome();
}
function buildPath() {
  const from = state.pathDraft.from, to = state.pathDraft.to;
  if (!from || !to) { showToast('Selecione origem e destino (ou clique nos nós).'); return; }
  if (from === to) { showToast('Origem e destino são o mesmo ponto.'); return; }
  if ((groupsById.has(from) || groupsById.has(to)) && state.endpoints === 'hidden') {
    state.endpoints = 'grouped'; relayout({ fit: false });
  }
  const paths = computePaths(from, to);
  if (!paths || !paths.length) { showToast('Sem caminho L2 entre os pontos escolhidos.'); return; }
  state.path = { from, to, paths, idx: 0 };
  state.selected = null;
  barMode = null;
  const touchesEdd = EDD_IDS.has(from) || EDD_IDS.has(to) ||
    paths.some(p => p.nodeIds.some(id => EDD_IDS.has(id)));
  if (touchesEdd && state.edd !== 'expanded') {
    state.edd = 'expanded';
    relayout({ fit: false });
  }
  renderPanel();
  render();
  updateChrome();
  fitPath();
}
function fitPath() {
  if (!state.path) return;
  const p = state.path.paths[state.path.idx];
  const ids = new Set(p.nodeIds);
  if (state.endpoints === 'grouped') {
    p.hops.forEach(h => { if (h.endpoint) { const g = groupsById.get(h.groupId); if (g) ids.add(g.cluster); } });
  }
  fitToIds(Array.from(ids));
}
function fitToIds(ids) {
  measure();
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const id of ids) {
    const p = pos.get(id); if (!p) continue;
    const s = nodeSize(id);
    x0 = Math.min(x0, p.x - s.w / 2); x1 = Math.max(x1, p.x + s.w / 2);
    y0 = Math.min(y0, p.y - s.h / 2); y1 = Math.max(y1, p.y + s.h / 2);
  }
  if (!isFinite(x0)) { fitView(); return; }
  const panelOpen = !$('#panel').classList.contains('hidden');
  const left = panelOpen ? 360 : 24, right = 24, top = 24, bottom = 40;
  const availW = Math.max(200, W - left - right), availH = Math.max(160, H - top - bottom);
  const bw = Math.max(60, x1 - x0), bh = Math.max(60, y1 - y0);
  const k = Math.max(0.28, Math.min(availW / (bw + 70), availH / (bh + 70), 1.08));
  view.k = k;
  view.x = left + availW / 2 - (x0 + x1) / 2 * k;
  view.y = top + availH / 2 - (y0 + y1) / 2 * k;
  applyView();
}

/* ---------- barra de filtros ---------- */
function renderFiltersBar() {
  const bar = $('#contextbar');
  bar.innerHTML =
    '<div class="ctx-group"><span class="ctx-label">ENDPOINTS</span><div class="segmented small">' +
      '<button class="seg" data-endpoints="grouped">Agrupados (SRV/EP)</button>' +
      '<button class="seg" data-endpoints="expanded">Individuais</button>' +
      '<button class="seg" data-endpoints="hidden">Ocultar</button></div></div>' +
    '<div class="ctx-sep"></div>' +
    '<div class="ctx-group"><span class="ctx-label">EXTERNOS</span><div class="segmented small">' +
      '<button class="seg" data-externos="nodes">Nós</button>' +
      '<button class="seg" data-externos="collapsed">Resumido</button>' +
      '<button class="seg" data-externos="hidden">Ocultar</button></div></div>' +
    '<div class="ctx-sep"></div>' +
    '<div class="ctx-group"><span class="ctx-label">EDD</span><div class="segmented small">' +
      '<button class="seg" data-edd="grouped">Agrupado</button>' +
      '<button class="seg" data-edd="expanded">Individuais</button>' +
      '<button class="seg" data-edd="hidden">Ocultar</button></div></div>' +
    '<div class="ctx-sep"></div>' +
    '<label class="check"><input type="checkbox" id="chkOneSided"> Enlaces de um lado (tracejados)</label>' +
    '<label class="check"><input type="checkbox" id="chkLabels"> Rótulos nos enlaces</label>' +
    (LATEST ? '<label class="check"><input type="checkbox" id="chkOnlyLatest"> Só vistos na última coleta</label>' : '') +
    '<button class="ctxbtn" data-act="fit">Ajustar à tela</button>' +
    '<div class="ctx-hint">Os filtros alteram apenas a visualização e o layout; o cálculo de caminhos usa sempre a topologia física completa. EDD = endpoints de clientes.</div>';
  $('#chkOneSided').checked = state.showOneSided;
  $('#chkLabels').checked = state.showEdgeLabels;
  const ol = $('#chkOnlyLatest'); if (ol) ol.checked = state.onlyLatest;
  $('#chkOneSided').addEventListener('change', e => { state.showOneSided = e.target.checked; render(); });
  $('#chkLabels').addEventListener('change', e => { state.showEdgeLabels = e.target.checked; render(); });
  if (ol) ol.addEventListener('change', e => { state.onlyLatest = e.target.checked; render(); });
  bar.querySelectorAll('[data-endpoints]').forEach(b => b.addEventListener('click', () => setEndpoints(b.dataset.endpoints)));
  bar.querySelectorAll('[data-externos]').forEach(b => b.addEventListener('click', () => setExternos(b.dataset.externos)));
  bar.querySelectorAll('[data-edd]').forEach(b => b.addEventListener('click', () => setEdd(b.dataset.edd)));
  bar.querySelector('[data-act="fit"]').addEventListener('click', () => fitView());
  updateChrome();
}

/* ---------- busca ---------- */
function buildSearchIndex() {
  SEARCH_INDEX = [];
  const nodePorts = {};
  for (const e of DATA.edges) {
    for (const pair of [[e.a, 'a'], [e.b, 'b']]) {
      const id = pair[0], side = pair[1];
      const arr = nodePorts[id] || (nodePorts[id] = []);
      e.links.forEach(l => arr.push(side === 'a' ? l.pa : l.pb));
    }
  }
  if (EDD_IDS.size) {
    SEARCH_INDEX.push({
      type: 'node', id: EDD_CLUSTER, label: `EDD · ${EDD_IDS.size} equipamentos`,
      sub: 'Endpoints de clientes (agrupados)', kind: 'Grupo', head: 'edd',
      text: ['edd', 'endpoints de clientes', 'clientes', 'grupo edd', ...Array.from(EDD_IDS).map(id => dispName(id))].join(' ').toLowerCase(),
    });
  }
  for (const n of DATA.nodes) {
    const vis = dispName(n.id), alias = aliasOf(n.id);
    SEARCH_INDEX.push({
      type: 'node', id: n.id, label: vis,
      sub: [shortModel(n.model), n.ips.join(', ')].filter(Boolean).join(' · ') || kindLabel(n),
      kind: n.edd ? 'EDD · cliente' : kindLabel(n), head: vis.toLowerCase(),
      text: [vis, alias, n.short, n.name, n.id, n.vendor, n.model, n.ips.join(' '), n.edd ? 'edd endpoint de cliente' : '', (nodePorts[n.id] || []).join(' ')].join(' ').toLowerCase(),
    });
  }
  for (const c of clusters) {
    const peerName = dispName(c.peer);
    SEARCH_INDEX.push({
      type: 'cluster', id: c.id, label: `${c.short} · ${peerName}`,
      sub: `${c.groups} grupos · ${c.ports} portas`, kind: 'Agrupamento', head: c.short.toLowerCase(),
      text: [c.short, c.peer_short, peerName, c.edge_sub, c.desc, c.lines.join(' '), c.id].join(' ').toLowerCase(),
    });
  }
  const peName = dispName(PE01);
  SEARCH_INDEX.push({
    type: 'cluster', id: EXT_CLUSTER, label: `Externos · ${peName}`, sub: `${EXT_NODES.length} pares L2`, kind: 'Agrupamento', head: 'externos',
    text: ['externos', 'pares externos', 'pe01', peName, EXT_NODES.map(n => `${dispName(n.id)} ${n.short} ${n.id} ${n.model}`).join(' ')].join(' ').toLowerCase(),
  });
  for (const g of DATA.groups) {
    const ports = g.uplinks.map(u => u.peer_port + ' ' + u.nic_port).join(' ');
    const peerName = dispName(g.peer);
    SEARCH_INDEX.push({
      type: 'group', id: g.id, label: g.id,
      sub: `${g.subtype_label} · ${groupModel(g)} · ${peerName}`, kind: 'Endpoint', head: g.id.toLowerCase(),
      text: [g.id, g.subtype_label, g.model, g.vendor, g.ips.join(' '), g.macs.join(' '), g.peer_short, peerName, ports].join(' ').toLowerCase(),
    });
  }
}
function computeSearchHits(scored) {
  const hits = new Set();
  scored.forEach(({ it }) => {
    let id = it.id;
    if (groupsById.has(id) && state.endpoints !== 'expanded') id = groupsById.get(id).cluster;
    if (EDD_IDS.has(id) && state.edd !== 'expanded') id = EDD_CLUSTER;
    hits.add(id);
  });
  return hits;
}
function runSearch(q) {
  const box = $('#searchResults');
  q = (q || '').trim().toLowerCase();
  if (!q) {
    box.classList.add('hidden'); box.innerHTML = '';
    state.searchHits = null; state.searchResults = []; state.searchIdx = -1;
    $('#searchClear').classList.add('hidden');
    render();
    return;
  }
  $('#searchClear').classList.remove('hidden');
  const toks = q.split(/\s+/);
  const scored = [];
  for (const it of SEARCH_INDEX) {
    if (!toks.every(t => it.text.indexOf(t) >= 0)) continue;
    let sc = 10;
    if (it.head === q) sc = 120; else if (it.head.indexOf(q) === 0) sc = 100; else if (it.head.indexOf(q) >= 0) sc = 70;
    if (/\d+\.\d+\.\d+\.\d+/.test(q) || /^[0-9a-f]{4}-/.test(q) || /^(xge|10ge|40ge|100ge|ge\d|cpanel)/i.test(q)) {
      if (it.text.indexOf(q) >= 0) sc = Math.max(sc, 60);
    }
    scored.push({ it, sc });
  }
  scored.sort((a, b) => b.sc - a.sc || a.it.label.localeCompare(b.it.label));
  state.searchResults = scored;
  state.searchIdx = -1;
  state.searchHits = scored.length ? computeSearchHits(scored) : new Set(['__none__']);
  render();
  box.innerHTML = scored.length
    ? scored.slice(0, 12).map(({ it }, i) => `<button class="result" data-si="${i}"><span class="r-kind">${esc(it.kind)}</span><span class="r-main">${esc(it.label)}</span><span class="r-sub">${esc(it.sub)}</span></button>`).join('')
    : '<div class="result-empty">Nada encontrado.</div>';
  box.classList.remove('hidden');
}
function closeSearchResults() {
  const box = $('#searchResults'); if (box) box.classList.add('hidden');
}
function highlightSearchIdx() {
  $$('#searchResults .result').forEach((el, i) => el.classList.toggle('sel', i === state.searchIdx));
  const el = $('#searchResults .result.sel'); if (el && el.scrollIntoView) el.scrollIntoView({ block: 'nearest' });
}
function chooseSearchResult(i) {
  const r = state.searchResults[i]; if (!r) return;
  const it = r.it;
  $('#search').value = '';
  state.searchHits = null; state.searchResults = []; state.searchIdx = -1;
  closeSearchResults(); $('#searchClear').classList.add('hidden');
  if (it.type === 'cluster') { selectCluster(it.id); centerNode(it.id); }
  else selectNode(it.id, { center: true });
  render();
}

/* ---------- tabelas (drawer) ---------- */
function openDrawer(tab) {
  if (state.drawer === tab) { closeDrawer(); return; }
  state.drawer = tab;
  document.body.classList.add('drawer-open');
  $$('.dtab').forEach(b => b.classList.toggle('active', b.dataset.drawer === tab));
  renderDrawer();
  updateNav();
  measure(); applyView();
}
function closeDrawer() {
  state.drawer = null;
  document.body.classList.remove('drawer-open');
  $$('.dtab').forEach(b => b.classList.remove('active'));
  updateNav();
  measure(); applyView();
}
function renderDrawer() {
  const body = $('#drawerBody'), tab = state.drawer;
  if (!tab) { body.innerHTML = ''; return; }
  if (tab === 'links') body.innerHTML = tableLinksHtml();
  else if (tab === 'devices') body.innerHTML = tableDevicesHtml();
  else if (tab === 'endpoints') body.innerHTML = tableEndpointsHtml();
  else if (tab === 'names') body.innerHTML = tableNamesHtml();
  else body.innerHTML = aboutHtml();
  body.scrollTop = 0;
}
function tableLinksHtml() {
  const KIND_ROW = { infra: 'L2 par', firewall: 'Firewall' };
  const rows = [];
  const edgesSorted = DATA.edges.slice().sort((a, b) => {
    const la = pairLabel(a).map(x => dispName(x.id)).join(' '), lb = pairLabel(b).map(x => dispName(x.id)).join(' ');
    return la.localeCompare(lb);
  });
  for (const e of edgesSorted) {
    const [t, b] = pairLabel(e);
    const ports = e.links.map(l => {
      const aTop = e.a === t.id;
      const pa = aTop ? l.pa : l.pb, pb = aTop ? l.pb : l.pa;
      return esc(`${pa} ↔ ${pb}${l.speed ? ' · ' + l.speed : ''}${l.dup_port ? ' · 2º vizinho' : ''}`);
    }).join('<br>');
    rows.push(`<tr data-row-type="edge" data-row-id="l2:${esc(e.id)}"><td class="nowrap">${KIND_ROW[e.kinds[0]] || 'L2 par'}</td>` +
      `<td class="nowrap"><b>${esc(dispName(t.id))}</b></td><td class="nowrap"><b>${esc(dispName(b.id))}</b></td>` +
      `<td class="num">${e.n}</td><td class="nowrap">${esc(e.speed_text)}</td>` +
      `<td class="nowrap">${e.confirmed ? '<span class="tag solid">confirmado</span>' : '<span class="tag dash">um lado</span>'}</td>` +
      `<td class="nowrap">${esc(e.lag_text || '—')}</td><td>${ports}</td></tr>`);
  }
  for (const n of DATA.nodes) {
    if (!n.irf || !n.irf.length) continue;
    for (const x of n.irf) {
      rows.push(`<tr data-row-type="node" data-row-id="${esc(n.id)}"><td class="nowrap">IRF</td><td class="nowrap"><b>${esc(dispName(n.id))}</b></td><td class="nowrap"><b>${esc(dispName(n.id))}</b></td>` +
        `<td class="num">1</td><td class="nowrap">—</td><td class="nowrap">${x.confirmed ? '<span class="tag solid">confirmado</span>' : '<span class="tag dash">um lado</span>'}</td>` +
        `<td class="nowrap">—</td><td><span class="mono">${esc(x.pa)} ↔ ${esc(x.pb)}</span></td></tr>`);
    }
  }
  for (const g of DATA.groups) {
    const ports = g.uplinks.map(u => esc(`${u.peer_port} · ${u.mac}`)).join('<br>');
    rows.push(`<tr data-row-type="group" data-row-id="${esc(g.id)}"><td class="nowrap">Endpoint</td><td class="nowrap"><b>${esc(dispName(g.peer))}</b></td>` +
      `<td class="nowrap"><b>${esc(g.id)}</b></td><td class="num">${g.ports}</td><td class="nowrap">—</td>` +
      `<td class="nowrap"><span class="tag dash">um lado</span></td><td class="nowrap">—</td><td>${ports}</td></tr>`);
  }
  return '<table class="dtable"><thead><tr><th>Tipo</th><th>A</th><th>B</th><th class="num">Enl.</th><th>Velocidade</th><th>Status</th><th>LAG</th><th>Portas / detalhe</th></tr></thead><tbody>' +
    rows.join('') + '</tbody></table>';
}
function tableDevicesHtml() {
  const ns = DATA.nodes.slice().sort((a, b) => dispName(a.id).localeCompare(dispName(b.id)));
  const rows = ns.map(n => {
    const conns = DATA.edges.filter(e => e.a === n.id || e.b === n.id);
    const nconn = conns.length + (n.irf && n.irf.length ? 1 : 0) + (clusterByPeerHas(n.id) ? 1 : 0);
    const alias = aliasOf(n.id);
    return `<tr data-row-type="node" data-row-id="${esc(n.id)}"><td class="nowrap"><b>${esc(dispName(n.id))}</b>${alias ? `<span class="alias-raw" title="Hostname LLDP">${esc(n.short)}</span>` : ''}</td><td>${esc(n.name)}</td>` +
      `<td class="nowrap">${esc(kindLabel(n))}${n.edd ? ' · EDD' : ''}</td>` +
      `<td class="nowrap">${esc(n.vendor || '—')}</td><td>${esc(n.model || '—')}</td>` +
      `<td class="nowrap mono">${esc(n.ips.join(', ') || '—')}</td>` +
      `<td class="nowrap">${n.irf && n.irf.length ? n.irf.length + '×' : '—'}</td><td class="num">${nconn}</td></tr>`;
  }).join('');
  return '<table class="dtable"><thead><tr><th>Dispositivo</th><th>Nome (LLDP)</th><th>Tipo</th><th>Fabricante</th><th>Modelo</th><th>IP(s) gerência</th><th>IRF</th><th class="num">Conexões</th></tr></thead><tbody>' + rows + '</tbody></table>';
}
function clusterByPeerHas(id) { for (const c of clusters) if (c.peer === id) return true; return false; }
function tableEndpointsHtml() {
  const rows = DATA.groups.map(g =>
    `<tr data-row-type="group" data-row-id="${esc(g.id)}"><td class="nowrap"><b>${esc(g.id)}</b></td><td class="nowrap">${esc(dispName(g.peer))}</td>` +
    `<td class="nowrap">${esc(g.subtype_label)}</td><td>${esc(groupModel(g))}</td><td class="mono">${esc(g.macs.join(' + '))}</td>` +
    `<td class="num">${g.ports}</td><td class="nowrap mono">${esc(g.ips.join(', ') || '—')}</td>` +
    `<td>${g.uplinks.map(u => esc(`${u.peer_port}`)).join(' + ')}</td></tr>`).join('');
  return '<table class="dtable"><thead><tr><th>Ref.</th><th>Peer</th><th>Subtipo</th><th>Modelo</th><th>MAC(s)</th><th class="num">Portas</th><th>IP(s) gerência</th><th>Portas no switch</th></tr></thead><tbody>' + rows + '</tbody></table>';
}
function tableNamesHtml() {
  const ns = DATA.nodes.slice().sort((a, b) => a.short.localeCompare(b.short));
  const rows = ns.map(n => {
    const alias = aliasOf(n.id);
    return `<tr data-alias-row="${esc(n.id)}"${alias ? ' class="aliased"' : ''}>` +
      `<td class="nowrap"><b>${esc(n.short)}</b><span class="alias-kind">${esc(kindLabel(n))}${n.edd ? ' · EDD' : ''}</span></td>` +
      `<td class="name-cell"><input class="alias-input" type="text" maxlength="60" autocomplete="off" spellcheck="false" ` +
        `data-alias-input="${esc(n.id)}" value="${esc(alias)}" placeholder="${esc(n.short)}" aria-label="Nome visível para ${esc(n.short)}"></td>` +
      `<td class="nowrap"><button class="ctxbtn" type="button" data-alias-reset="${esc(n.id)}"${alias ? '' : ' disabled'}>Usar original</button></td></tr>`;
  }).join('');
  const any = Object.keys(hostAliases).length > 0;
  return '<div class="alias-bar"><span class="alias-help">O <b>nome visível</b> troca o hostname só na interface (grafo, painéis, busca e tabelas). ' +
    'IDs, caminhos e dados não mudam. Fica salvo neste navegador até você alterar ou restaurar.</span>' +
    `<button class="ctxbtn" type="button" data-alias-reset-all${any ? '' : ' disabled'}>Restaurar todos</button></div>` +
    '<table class="dtable names-table"><thead><tr><th>De (hostname)</th><th>Para (nome visível)</th><th>Ações</th></tr></thead><tbody>' + rows + '</tbody></table>';
}
function aboutHtml() {
  const c = DATA.meta.counts, m = DATA.meta;
  const inp = m.inputs.map(i => {
    const name = nodesById.has(i.device) ? dispName(i.device) : i.short;
    return `<li><b>${esc(name)}</b> — ${esc(i.format)} · ${i.records} registros de vizinho</li>`;
  }).join('');
  const confirmedList = DATA.edges.filter(e => e.confirmed).map(e => `${dispName(e.a)} ↔ ${dispName(e.b)}`).join(', ');
  const peName = esc(dispName(PE01));
  const swId = idByShort['sw-dm-ciser_avato'];
  const swName = esc(swId ? dispName(swId) : 'sw-dm-ciser_avato');
  return '<div class="about">' +
    `<h3>${esc(m.title)} — ${esc(m.subtitle)}</h3>` +
    `<p>Fonte: <code>${esc(m.source)}</code> · gerado em ${esc(m.generated_at)}. ` +
    `${c.devices} dispositivos de rede · ${c.endpoints} portas de endpoint (${c.nic_ports} NIC/ALOM + ${c.ap_ports} AP) em ${c.groups} grupos · ` +
    `${c.total} enlaces lógicos = ${c.endpoints} endpoints + ${c.pairs} pares L2 (${c.subif_pairs} com subinterface VLAN) + ${c.stack} IRF/stack.</p>` +
    `<p><b>Entradas processadas:</b></p><ul>${inp}</ul>` +
    '<h3>Como ler</h3><ul>' +
    '<li><b>Linha sólida</b> = par visto nos dois lados (confirmado): ' + esc(confirmedList || '—') + '. IRF internos também são confirmados.</li>' +
    '<li><b>Linha tracejada</b> = visto em apenas um lado da amostra (o outro equipamento não estava na coleta ou é externo).</li>' +
    '<li>A posição dos nós no desenho é apenas visual: o mapa não classifica equipamentos por papel na arquitetura nem representa VLANs, rotas ou direção de fluxo.</li>' +
    '<li><b>EDD</b> reúne os endpoints de clientes (switches de acesso vistos de um lado só). Eles ficam agrupados por padrão no nó <b>EDD</b> e podem ser expandidos no painel do grupo ou em <b>Filtros e destaque → EDD</b>.</li>' +
    '<li><b>SRV/EP</b> são agrupamentos heurísticos de endpoints (NIC/iLO/AP) por MAC/chassi; NICs DCBX (sem System Name) ficaram separadas.</li>' +
    `<li><b>${peName}</b> foi coletado em modo resumido (sem descrição/velocidade); <b>${swName}</b> não tem System description no LLDP.</li></ul>` +
    '<h3>Tema</h3><p>Use o seletor <b>Claro / Escuro</b> no topo (ou a tecla <code>T</code>) para alternar o tema; a escolha fica salva neste navegador e também pode ser passada por link: <code>index.html#theme=dark</code>.</p>' +
    '<h3>Nomes visíveis</h3><p>Abra <b>Nomes</b> na barra superior ou na aba inferior para definir um nome visível para cada host na tabela <b>De (hostname) → Para (nome visível)</b>. O nome vale só para exibição no seu navegador (grafo, painéis, busca e tabelas), fica salvo em <code>localStorage</code> até você alterar ou restaurar, e não muda IDs, caminhos nem os dados.</p>' +
    '<h3>Modos</h3><ul>' +
    '<li><b>Visão geral</b>: arraste nós, use a roda para zoom, clique em nós/enlaces para detalhes; duplo clique no fundo ajusta à tela.</li>' +
    '<li><b>Caminho</b>: escolha DE e PARA (ou clique nos nós) e trace o caminho mínimo; caminhos múltiplos com o mesmo número de saltos aparecem como “Caminho N”.</li>' +
    '<li><b>Filtros e destaque</b>: endpoints agrupados/individuais/ocultos, externos como nós/resumidos/ocultos, EDD agrupado/individual/oculto, enlaces de um lado, rótulos e layout Força.</li></ul>' +
    '<h3>Publicar / servir</h3>' +
    '<p>Este arquivo é autocontido (CSS + JS + dados embutidos): funciona aberto direto (<code>file://</code>) ou servido por <code>python3 -m http.server 8000 --directory out</code>. ' +
    'Para regenerar: <code>python3 parse_lldp.py raw_lldp.txt novos_lldp.txt --outdir out</code>.</p>' +
    '<p>Arquivos estáticos: <a href="map_all.png" target="_blank" rel="noopener">map_all.png</a> · <a href="map_all.svg" target="_blank" rel="noopener">map_all.svg</a> · ' +
    '<a href="REPORT.md" target="_blank" rel="noopener">REPORT.md</a> · <a href="topology.json" target="_blank" rel="noopener">topology.json</a></p>' +
    '</div>';
}

/* ---------- legenda ---------- */
function renderLegend() {
  const body = $('#legendBody'); if (!body) return;
  const P = pal();
  const c = DATA.meta.counts;
  const dot = (col, txt) => `<span style="display:inline-flex;align-items:center;gap:4px;margin-right:7px"><span class="dot" style="background:${col}"></span>${esc(txt)}</span>`;
  let h = '';
  h += `<div class="lg-row"><span class="lg-line"></span> Confirmado nos dois lados (${c.confirmed_pairs} pares)</div>`;
  h += '<div class="lg-row"><span class="lg-line dash"></span> Visto em um lado só (demais pares)</div>';
  h += '<div class="lg-row"><span class="lg-line orange"></span> Caminho selecionado (modo Caminho)</div>';
  h += '<div class="lg-sep"></div>';
  h += '<div class="lg-row"><b>NIC:</b> ' + dot(P.nicM.m225p.bd, 'M225p') + dot(P.nicM.bcm.bd, 'BCM57412') + dot(P.nicM.p225p.bd, 'P225p') + '</div>';
  h += '<div class="lg-row"><b>Outros:</b> ' + dot(P.sub.alom.bd, 'iLO/ALOM') + dot(P.sub.dcbx.bd, 'DCBX') + dot(P.sub.emulex.bd, 'Emulex') + dot(P.sub.ap.bd, 'AP') + '</div>';
  h += '<div class="lg-row"><b>Fabricante:</b> ' + Object.keys(P.vendor).map(v => dot(P.vendor[v].bd, v)).join('') + '</div>';
  h += '<div class="lg-sep"></div>';
  if (EDD_IDS.size) h += `<div class="lg-row"><b>EDD:</b> ${EDD_IDS.size} endpoints de clientes agrupados (expanda no nó EDD ou em Filtros)</div>`;
  h += `<div class="lg-row lg-muted">Fontes: ${esc(DATA.meta.source)} · gerado ${esc(DATA.meta.generated_at)}</div>`;
  body.innerHTML = h;
  const lg = $('#legend');
  lg.classList.toggle('collapsed', state.legendCollapsed);
  $('#legendToggle').textContent = state.legendCollapsed ? '▸' : '▾';
}

/* ---------- tema claro / escuro ---------- */
const THEME_KEY = 'fabricmap-theme';
function applyTheme(theme, opts) {
  theme = theme === 'dark' ? 'dark' : 'light';
  currentTheme = theme;
  state.theme = theme;
  document.documentElement.setAttribute('data-theme', theme);
  $$('.themebtn').forEach(b => {
    const on = b.dataset.themeSet === theme;
    b.classList.toggle('active', on);
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
  });
  const mt = document.querySelector('meta[name="theme-color"]');
  if (mt) mt.setAttribute('content', theme === 'dark' ? '#0D1729' : '#FFFFFF');
  if (opts && opts.persist) { try { localStorage.setItem(THEME_KEY, theme); } catch (e) { /* arquivo local / modo privado */ } }
  renderLegend();
  render();
  renderPanel();
}
function setTheme(theme, opts) {
  theme = theme === 'dark' ? 'dark' : 'light';
  if (theme === state.theme) return;
  applyTheme(theme, { persist: !(opts && opts.silent) });
  if (!(opts && opts.silent)) showToast(theme === 'dark' ? 'Modo escuro ativado' : 'Modo claro ativado');
}
function savedTheme() {
  try { const v = localStorage.getItem(THEME_KEY); return (v === 'dark' || v === 'light') ? v : null; } catch (e) { return null; }
}

/* ---------- chrome estatico ---------- */
function updateStaticChrome() {
  const c = DATA.meta.counts, m = DATA.meta;
  $('#sourcePill').textContent = m.source;
  $('#sourcePill').title = m.inputs.map(i => `${i.short} (${i.format}, ${i.records} registros)`).join(' · ');
  $('#chipDevices').textContent = c.devices + ' dispositivos';
  $('#statLine').textContent = `${c.devices} dispositivos · ${c.endpoints} portas de endpoint · ${c.groups} grupos · ${c.total} enlaces lógicos`;
  $('#cntLinks').textContent = c.total;
  $('#cntDevices').textContent = c.devices;
  $('#cntEndpoints').textContent = c.groups;
  const cn = $('#cntNames'); if (cn) cn.textContent = Object.keys(hostAliases).length;
  document.title = `NetMap · ${m.title} — LLDP`;
}

/* ---------- nomes visiveis: atualizacao das telas ---------- */
let aliasSaveWarned = false;
function updateAliasBadge() {
  const cn = $('#cntNames'); if (cn) cn.textContent = Object.keys(hostAliases).length;
}
function syncAliasRow(row, id) {
  if (!row) return;
  row.classList.toggle('aliased', !!aliasOf(id));
  const rb = row.querySelector('[data-alias-reset]');
  if (rb) rb.disabled = !aliasOf(id);
  const all = $('#drawerBody [data-alias-reset-all]');
  if (all) all.disabled = !Object.keys(hostAliases).length;
}
function refreshAliasViews() {
  buildSearchIndex();
  barMode = null;
  updateChrome();
  renderLegend();
  render();
  renderPanel();
  if (state.drawer && state.drawer !== 'names') renderDrawer();
  const si = $('#search');
  if (si && si.value.trim()) runSearch(si.value);
  updateAliasBadge();
}
function applyHostAlias(id, value) {
  const saved = setHostAlias(id, value);
  refreshAliasViews();
  if (!saved && !aliasSaveWarned) {
    aliasSaveWarned = true;
    showToast('Nome visível aplicado só nesta sessão: não foi possível salvar no navegador.');
  }
}

/* ---------- eventos globais ---------- */
function bindEvents() {
  $$('.seg[data-mode]').forEach(b => b.addEventListener('click', () => setMode(b.dataset.mode)));
  $$('.seg[data-layout]').forEach(b => b.addEventListener('click', () => setLayout(b.dataset.layout)));
  $$('.navlink').forEach(b => b.addEventListener('click', () => {
    const nav = b.dataset.nav;
    if (nav === 'graph') { if (state.drawer) closeDrawer(); setMode('overview'); }
    else openDrawer(nav);
  }));

  $('#panelClose').addEventListener('click', () => {
    state.path = null; state.selected = null;
    render(); renderPanel(); updateChrome();
  });
  $('#panelBody').addEventListener('click', ev => {
    const tab = ev.target.closest('[data-pathtab]');
    if (tab) { state.path.idx = +tab.dataset.pathtab; render(); renderPanel(); return; }
    const act = ev.target.closest('[data-act]');
    if (act) { panelAction(act.dataset.act, act.dataset.arg); return; }
    const gn = ev.target.closest('[data-goto-node]');
    if (gn) { selectNode(gn.dataset.gotoNode, { center: true }); return; }
    const ge = ev.target.closest('[data-goto-edge]');
    if (ge) { selectEdge(ge.dataset.gotoEdge); }
  });

  // busca
  const si = $('#search');
  si.addEventListener('input', () => runSearch(si.value));
  si.addEventListener('focus', () => { if (si.value.trim()) runSearch(si.value); });
  si.addEventListener('keydown', ev => {
    const box = $('#searchResults');
    if (box.classList.contains('hidden')) return;
    const n = Math.min(12, state.searchResults.length);
    if (ev.key === 'ArrowDown') { ev.preventDefault(); state.searchIdx = Math.min(n - 1, state.searchIdx + 1); highlightSearchIdx(); }
    else if (ev.key === 'ArrowUp') { ev.preventDefault(); state.searchIdx = Math.max(0, state.searchIdx - 1); highlightSearchIdx(); }
    else if (ev.key === 'Enter') { ev.preventDefault(); chooseSearchResult(state.searchIdx >= 0 ? state.searchIdx : 0); }
    else if (ev.key === 'Escape') { closeSearchResults(); si.blur(); }
  });
  $('#searchClear').addEventListener('click', () => { si.value = ''; runSearch(''); si.focus(); });
  $('#searchResults').addEventListener('click', ev => {
    const b = ev.target.closest('[data-si]');
    if (b) chooseSearchResult(+b.dataset.si);
  });
  document.addEventListener('pointerdown', ev => {
    if (!ev.target.closest || !ev.target.closest('.searchwrap')) closeSearchResults();
  });

  // tema claro / escuro
  $$('.themebtn').forEach(b => b.addEventListener('click', () => setTheme(b.dataset.themeSet)));

  // legenda
  $('#legendToggle').addEventListener('click', ev => { ev.stopPropagation(); state.legendCollapsed = !state.legendCollapsed; renderLegend(); });
  $('#legend').querySelector('.legend-head').addEventListener('click', () => { state.legendCollapsed = !state.legendCollapsed; renderLegend(); });

  // zoom
  $('#zoomIn').addEventListener('click', () => { measure(); zoomAt(W / 2, H / 2, 1.25); });
  $('#zoomOut').addEventListener('click', () => { measure(); zoomAt(W / 2, H / 2, 0.8); });
  $('#zoomFit').addEventListener('click', () => fitView());
  $('#zoomFull').addEventListener('click', () => {
    if (document.fullscreenElement) document.exitFullscreen();
    else if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen();
  });

  // svg
  svg.addEventListener('pointerdown', onSvgPointerDown);
  svg.addEventListener('pointermove', onPointerMove);
  svg.addEventListener('pointerup', onPointerUp);
  svg.addEventListener('pointercancel', onPointerUp);
  svg.addEventListener('wheel', ev => {
    ev.preventDefault();
    const r = svg.getBoundingClientRect();
    const f = Math.exp(-ev.deltaY * 0.0015);
    zoomAt(ev.clientX - r.left, ev.clientY - r.top, f);
  }, { passive: false });
  svg.addEventListener('dblclick', ev => {
    const t = ev.target;
    if (t && t.closest && (t.closest('.n-card') || t.closest('.e-hit') || t.closest('.frame-title'))) return;
    fitView();
  });

  // drawer
  $$('.dtab').forEach(b => b.addEventListener('click', () => openDrawer(b.dataset.drawer)));
  $('#drawerClose').addEventListener('click', () => closeDrawer());
  $('#drawerBody').addEventListener('click', ev => {
    const resetAll = ev.target.closest('[data-alias-reset-all]');
    if (resetAll) {
      hostAliases = {}; saveHostAliases(); refreshAliasViews(); renderDrawer();
      showToast('Nomes visíveis restaurados');
      return;
    }
    const resetOne = ev.target.closest('[data-alias-reset]');
    if (resetOne) {
      const id = resetOne.dataset.aliasReset;
      const row = resetOne.closest('[data-alias-row]');
      const inp = row && row.querySelector('[data-alias-input]');
      if (inp) inp.value = '';
      setHostAlias(id, '');
      syncAliasRow(row, id);
      refreshAliasViews();
      return;
    }
    const tr = ev.target.closest('tr[data-row-type]'); if (!tr) return;
    const type = tr.dataset.rowType, id = tr.dataset.rowId;
    if (type === 'edge') selectEdge(id);
    else selectNode(id, { center: true });
  });
  $('#drawerBody').addEventListener('input', ev => {
    const inp = ev.target.closest('[data-alias-input]'); if (!inp) return;
    const id = inp.dataset.aliasInput;
    applyHostAlias(id, inp.value);
    syncAliasRow(inp.closest('[data-alias-row]'), id);
  });
  $('#drawerBody').addEventListener('focusout', ev => {
    const inp = ev.target.closest('[data-alias-input]'); if (!inp) return;
    inp.value = aliasOf(inp.dataset.aliasInput);
  });

  window.addEventListener('keydown', ev => {
    if (ev.key === 'Escape') {
      const box = $('#searchResults');
      if (box && !box.classList.contains('hidden')) { closeSearchResults(); return; }
      if (state.path) { clearPath(); return; }
      if (state.selected) clearSelection();
      return;
    }
    const tag = (ev.target && ev.target.tagName) || '';
    if ((ev.key === 't' || ev.key === 'T') && !ev.ctrlKey && !ev.metaKey && !ev.altKey && !/^(INPUT|TEXTAREA|SELECT)$/.test(tag)) {
      setTheme(state.theme === 'dark' ? 'light' : 'dark');
    }
  });

  if (window.ResizeObserver) new ResizeObserver(() => { measure(); applyView(); }).observe(stage);
  window.addEventListener('resize', () => { measure(); applyView(); });
}

function parseHash() {
  const h = location.hash.replace(/^#/, '');
  const q = {};
  if (!h) return q;
  h.split('&').forEach(kv => {
    const i = kv.indexOf('=');
    if (i > 0) { try { q[kv.slice(0, i)] = decodeURIComponent(kv.slice(i + 1)); } catch (e) { q[kv.slice(0, i)] = kv.slice(i + 1); } }
  });
  return q;
}
function init() {
  const q = parseHash();
  if (['grouped', 'expanded', 'hidden'].indexOf(q.endpoints) >= 0) state.endpoints = q.endpoints;
  if (['nodes', 'collapsed', 'hidden'].indexOf(q.externos) >= 0) state.externos = q.externos;
  if (['grouped', 'expanded', 'hidden'].indexOf(q.edd) >= 0) state.edd = q.edd;
  if (q.layout === 'force') state.layout = 'force';
  else if (q.layout === 'fabric' || q.layout === 'ordered') state.layout = 'fabric';
  if (['overview', 'paths', 'filters'].indexOf(q.mode) >= 0) state.mode = q.mode;
  if (q.theme === 'dark' || q.theme === 'light') applyTheme(q.theme, { persist: false });
  else applyTheme(savedTheme() || 'light', { persist: false });
  if (q.legend === '1') state.legendCollapsed = false;
  if (q.labels === '0') state.showEdgeLabels = false;
  if (q.onesided === '0') state.showOneSided = false;
  measure();
  buildSearchIndex();
  updateStaticChrome();
  renderLegend();
  bindEvents();
  updateChrome();
  relayout({ fit: true });
  updateChrome();
  if (q.from && q.to) { state.pathDraft = { from: q.from, to: q.to }; buildPath(); }
  if (q.sel) {
    const s = q.sel;
    if (s.indexOf('edge:') === 0) selectEdge(s.slice(5));
    else if (s.indexOf('cluster:') === 0) selectCluster(s.slice(8));
    else if (s.indexOf('node:') === 0) selectNode(s.slice(5));
  }
  if (q.drawer && ['links', 'devices', 'endpoints', 'names', 'about'].indexOf(q.drawer) >= 0) openDrawer(q.drawer);
}
init();
