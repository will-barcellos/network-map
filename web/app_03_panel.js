/* ====================================================================== *
 *  03 - selecao, painel lateral (detalhes e caminhos)
 * ====================================================================== */
function showToast(msg) {
  const t = $('#toast'); if (!t) return;
  t.textContent = msg; t.classList.remove('hidden');
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => t.classList.add('hidden'), 2400);
}

function ensureVisible(id) {
  let changed = false;
  if (groupsById.has(id) && state.endpoints !== 'expanded') { state.endpoints = 'expanded'; changed = true; }
  if (clustersById.has(id) && state.endpoints !== 'grouped') { state.endpoints = 'grouped'; changed = true; }
  if (id === EXT_CLUSTER && state.externos !== 'collapsed') { state.externos = 'collapsed'; changed = true; }
  if (id === EDD_CLUSTER && state.edd !== 'grouped') { state.edd = 'grouped'; changed = true; }
  const n = nodesById.get(id);
  if (n && n.type === 'external' && state.externos !== 'nodes') { state.externos = 'nodes'; changed = true; }
  if (n && n.edd && state.edd !== 'expanded') { state.edd = 'expanded'; changed = true; }
  if (changed) relayout({ fit: false });
  return changed;
}

function selectNode(id, opts) {
  if (!id) return;
  if (clustersById.has(id)) { selectCluster(id); return; }
  const moved = ensureVisible(id);
  if (!isVisible(id)) return;
  state.selected = { type: 'node', id };
  render();
  renderPanel();
  if ((opts && opts.center) || moved) centerNode(id);
  updateChrome();
}
function selectCluster(id, opts) {
  if (!clustersById.has(id) && id !== EXT_CLUSTER) return;
  if (clustersById.has(id) && state.endpoints !== 'grouped' && !(opts && opts.keep)) {
    state.endpoints = 'grouped';
    relayout({ fit: false });
  }
  if (id === EXT_CLUSTER && state.externos !== 'collapsed') {
    state.externos = 'collapsed';
    relayout({ fit: false });
  }
  state.selected = { type: 'cluster', id };
  render();
  renderPanel();
  updateChrome();
}
function selectEdge(key) {
  const e = DATA.edges.find(x => 'l2:' + x.id === key);
  if (!e) return;
  let changed = false;
  for (const sid of [e.a, e.b]) {
    const n = nodesById.get(sid);
    if (n && n.type === 'external' && state.externos !== 'nodes') { state.externos = 'nodes'; changed = true; }
  }
  if (changed) relayout({ fit: false });
  state.selected = { type: 'edge', id: key };
  render();
  renderPanel();
  if (changed) fitView();
  updateChrome();
}
function clearSelection() {
  state.selected = null;
  render();
  renderPanel();
  updateChrome();
}
function clearPath(silent) {
  state.path = null;
  if (!silent) { render(); renderPanel(); updateChrome(); }
}

/* ---------- helpers de apresentacao ---------- */
const VENDOR_TAG = { Huawei: 'green', HPE: 'green', Datacom: 'purple', Fortinet: 'red', MikroTik: 'amber', Dell: 'gray' };
const vendorTag = v => VENDOR_TAG[v] || 'gray';
function pairLabel(e) {
  const a = nodesById.get(e.a), b = nodesById.get(e.b);
  if (!a || !b) return [a, b];
  return dispName(a.id).localeCompare(dispName(b.id)) <= 0 ? [a, b] : [b, a];
}
function connHtml(cn) {
  const links = (cn.links && cn.links.length)
    ? `<div class="conn-body">${cn.links.map(l => `<div class="lk"><span class="lk-ports">${esc(l.ports)}</span><span class="lk-meta">${esc(l.meta)}</span></div>`).join('')}</div>`
    : '';
  const attr = cn.act ? `data-act="${esc(cn.act)}" data-arg="${esc(cn.arg || '')}"` : `data-goto-node="${esc(cn.peerId || '')}"`;
  return `<div class="conn"><button class="conn-head" ${attr}>` +
    `<span class="dot" style="background:${cn.color || pal().unknown.bd}"></span><strong>${esc(cn.label)}</strong>` +
    `<span class="conn-meta">${esc(cn.meta || '')}</span></button>${links}</div>`;
}
function nodeDotColor(id) {
  if (clustersById.has(id) || id === EXT_CLUSTER) return pal().cluster.bd;
  if (groupsById.has(id)) return groupStyle(groupsById.get(id)).bd;
  return nodeColors(id).bd;
}
function nodeConnsHtml(id) {
  const out = [];
  const n = nodesById.get(id);
  let extSummary = null, eddSummary = null;
  for (const e of DATA.edges) {
    if (e.a !== id && e.b !== id) continue;
    const other = e.a === id ? e.b : e.a;
    const on = nodesById.get(other);
    if (on && on.type === 'external' && state.externos !== 'nodes') {
      if (!extSummary) extSummary = { n: 0, links: 0 };
      extSummary.n++; extSummary.links += e.n;
      continue;
    }
    if (on && on.edd && state.edd !== 'expanded') {
      if (!eddSummary) eddSummary = { devs: new Set(), links: 0 };
      eddSummary.devs.add(other); eddSummary.links += e.n;
      continue;
    }
    const links = e.links.map(l => {
      const local = e.a === id ? l.pa : l.pb, remote = e.a === id ? l.pb : l.pa;
      const lagId = e.a === id ? l.lag_a : l.lag_b;
      const meta = [l.speed || '', lagId ? 'LAG id ' + lagId : '', l.confirmed ? 'confirmado' : 'um lado', l.dup_port ? '2º vizinho na mesma porta' : ''].filter(Boolean).join(' · ');
      return { ports: `${local} ↔ ${remote}`, meta };
    });
    out.push({ peerId: other, label: dispName(other), color: nodeDotColor(other), meta: `${e.n} enlace${e.n === 1 ? '' : 's'} · ${e.speed_text}`, links });
  }
  if (extSummary) {
    out.push({ peerId: EXT_CLUSTER, label: `Externos · ${extSummary.n} pares`, color: pal().unknown.bd, meta: `${extSummary.links} enlaces L2`, links: [] });
  }
  if (eddSummary) {
    out.push({ peerId: EDD_CLUSTER, label: `EDD · ${eddSummary.devs.size} equipamentos`, color: pal().cluster.bd, meta: `${eddSummary.links} enlaces`, links: [] });
  }
  const c = clusterByPeer.get(id);
  if (c) {
    const m = [];
    if (state.endpoints === 'grouped') m.push(`${c.ports} portas${c.is_srv ? ' NIC' : ''} · ${c.groups} grupos`);
    else if (state.endpoints === 'expanded') m.push(`${c.groups} grupos individuais no grafo`);
    else m.push(`${c.ports} portas · ${c.groups} grupos (ocultos)`);
    out.push({
      peerId: c.id, label: `${c.short} · ${c.is_srv ? 'servidores' : 'endpoints'}`, color: pal().cluster.bd,
      meta: m.join(' · '), links: [{ ports: c.lines[0], meta: c.edge_sub }],
    });
  }
  return out;
}
function connectionsSection(id) {
  const conns = nodeConnsHtml(id);
  if (!conns.length) return '';
  return `<h3 class="p-h">Conexões (${conns.length})</h3>` + conns.map(connHtml).join('');
}

function nodeHtml(id) {
  const n = nodesById.get(id);
  if (!n) return '';
  const kind = n.type === 'external' ? `PAR L2 EXTERNO · ${esc(dispName(PE01))}` : kindLabel(n).toUpperCase();
  let h = `<div class="p-kind">${n.edd ? 'EDD · ENDPOINT DE CLIENTE · ' : ''}${kind}</div>`;
  const sub = [];
  if (hostAliases[id]) sub.push(n.short);
  if (n.name && n.name !== n.short) sub.push(n.name);
  h += `<h2 class="p-name">${esc(dispName(id))}${sub.length ? `<span class="p-full">${esc(sub.join(' · '))}</span>` : ''}</h2>`;
  h += '<div class="p-tags">';
  h += `<span class="tag ${vendorTag(n.vendor)}">${esc(n.vendor || 'fabricante não informado')}</span>`;
  if (n.model) h += `<span class="tag">${esc(n.model)}</span>`;
  if (n.irf && n.irf.length) h += '<span class="tag amber">IRF / stack</span>';
  if (n.edd) h += '<span class="tag amber">EDD · endpoint de cliente</span>';
  if (LATEST && isStaleId(id)) h += '<span class="tag dash">não visto na última coleta</span>';
  h += `<span class="tag ${n.type === 'external' ? 'dash' : 'solid'}">${n.type === 'external' ? esc(`visto só pelo ${dispName(PE01)}`) : 'visto em LLDP'}</span>`;
  h += '</div>';
  h += '<table class="p-kv">';
  h += `<tr><th>Tipo</th><td>${esc(kindLabel(n))}</td></tr>`;
  h += `<tr><th>IP gerência</th><td class="mono">${esc(n.ips.join(' · ') || '—')}</td></tr>`;
  h += `<tr><th>Última coleta</th><td class="mono">${esc(n.last_seen || '—')}</td></tr>`;
  if (n.irf && n.irf.length) h += `<tr><th>IRF</th><td class="mono">${n.irf.map(x => esc(`${x.pa} ↔ ${x.pb}`) + (x.confirmed ? '' : ' (um lado)')).join('<br>')}</td></tr>`;
  if (n.notes && n.notes.length) h += `<tr><th>Observação</th><td>${esc(n.notes.join(' · '))}</td></tr>`;
  h += '</table>';
  if (n.edd) h += '<div class="p-actions"><button class="ctxbtn" data-act="collapse-edd">Recolher no grupo EDD</button></div>';
  h += connectionsSection(id);
  return h;
}

function eddHtml() {
  const ids = Array.from(EDD_IDS);
  const models = new Map(), peers = new Map();
  for (const id of ids) {
    const n = nodesById.get(id);
    if (!n) continue;
    const m = n.model || n.vendor || 'modelo não informado';
    models.set(m, (models.get(m) || 0) + 1);
  }
  for (const e of DATA.edges) {
    const ae = nodesById.get(e.a), be = nodesById.get(e.b);
    const aEdd = !!(ae && ae.edd), bEdd = !!(be && be.edd);
    if (aEdd === bEdd) continue;
    const peer = aEdd ? e.b : e.a;
    const rec = peers.get(peer) || { links: 0, devs: new Set() };
    rec.links += e.n; rec.devs.add(aEdd ? e.a : e.b);
    peers.set(peer, rec);
  }
  const modelTxt = Array.from(models.entries()).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
    .map(([m, n]) => `${m}: ${n}`).join(' · ');
  const peerTxt = Array.from(peers.entries()).sort((a, b) => b[1].links - a[1].links)
    .map(([pid, r]) => `${dispName(pid)} (${r.devs.size} equipamentos, ${r.links} enlaces)`).join(' · ');
  let h = '<div class="p-kind">GRUPO EDD · ENDPOINTS DE CLIENTES</div>';
  h += `<h2 class="p-name">EDD<span class="p-full">${ids.length} equipamentos</span></h2>`;
  h += `<div class="p-tags"><span class="tag amber">${ids.length} dispositivos</span><span class="tag">agrupados por padrão</span></div>`;
  h += '<div class="p-note">Equipamentos classificados como EDD (endpoints de clientes). Ficam resumidos neste grupo para não poluir o diagrama; expanda para ver os cartões e enlaces individuais.</div>';
  h += '<table class="p-kv">';
  h += `<tr><th>Equipamentos</th><td>${ids.length}</td></tr>`;
  if (modelTxt) h += `<tr><th>Modelos</th><td>${esc(modelTxt)}</td></tr>`;
  if (peerTxt) h += `<tr><th>Conectados a</th><td>${esc(peerTxt)}</td></tr>`;
  h += '</table>';
  h += `<div class="p-actions">${state.edd === 'expanded'
    ? '<button class="ctxbtn" data-act="collapse-edd">Recolher EDD</button>'
    : `<button class="ctxbtn primary" data-act="expand-edd">Expandir EDD (${ids.length} dispositivos)</button>`}</div>`;
  return h;
}

function groupNote(g) {
  if (g.subtype === 'nic' && g.dual) return 'Grupo provável: 2 portas do mesmo adaptador/servidor (MACs consecutivos XOR 1, mesmo modelo e mesmo peer). Confirmar no inventário.';
  if (g.subtype === 'nic') return 'NIC avulsa: MAC sem par consecutivo (XOR 1) na amostra; pode ser 1 porta de um adaptador dual-port com a outra porta em outro lugar.';
  if (g.subtype === 'alom') return 'iLO/ALOM: duas portas agrupadas pelo mesmo Chassis ID (equipamento físico único).';
  if (g.subtype === 'dcbx') return 'NIC DCBX: anunciada sem System Name/Description (apenas MAC e caps stationOnly); usada para armazenamento (PFC/iSCSI).';
  if (g.subtype === 'emulex') return 'Adaptador Emulex OneConnect 10Gb; uma única porta na amostra.';
  if (g.subtype === 'ap') return `Access point Wi-Fi (Ubiquiti UAP-AC-Lite) ligado ao ${dispName(g.peer)}.`;
  return '';
}
function groupHtml(id) {
  const g = groupsById.get(id); if (!g) return '';
  const peerName = dispName(g.peer);
  let h = `<div class="p-kind">ENDPOINT · ${esc(g.subtype_label.toUpperCase())}</div>`;
  h += `<h2 class="p-name">${esc(g.id)}<span class="p-full">${esc(groupModel(g))}</span></h2>`;
  h += `<div class="p-tags"><span class="tag amber">${esc(groupTag(g))}</span><span class="tag">${esc(peerName)}</span>`;
  if (g.vendor && g.vendor !== 'Unknown') h += `<span class="tag ${vendorTag(g.vendor)}">${esc(g.vendor)}</span>`;
  h += '</div>';
  h += '<table class="p-kv">';
  h += `<tr><th>Ligado a</th><td>${esc(peerName)}</td></tr>`;
  h += `<tr><th>Subtipo</th><td>${esc(g.subtype_label)}</td></tr>`;
  h += `<tr><th>Modelo</th><td>${esc(g.model || '—')}</td></tr>`;
  if (g.ips.length) h += `<tr><th>IP gerência</th><td class="mono">${esc(g.ips.join(' · '))}</td></tr>`;
  h += `<tr><th>MAC(s)</th><td class="mono">${esc(g.macs.join(' + '))}</td></tr>`;
  h += `<tr><th>Portas</th><td>${g.ports} porta${g.ports === 1 ? '' : 's'} no ${esc(peerName)}</td></tr>`;
  if (g.last_seen) h += `<tr><th>Última coleta</th><td class="mono">${esc(g.last_seen)}</td></tr>`;
  h += '</table>';
  h += `<div class="p-note">${esc(groupNote(g))}</div>`;
  h += `<h3 class="p-h">Portas no ${esc(peerName)}</h3>`;
  const links = g.uplinks.map(u => ({ ports: `${u.peer_port} ↔ ${u.mac}`, meta: `MAC ${u.mac}` }));
  h += connHtml({ peerId: g.peer, label: peerName, color: nodeDotColor(g.peer), meta: `${g.ports} porta${g.ports === 1 ? '' : 's'}`, links });
  return h;
}

function clusterHtml(cid) {
  const peName = dispName(PE01);
  if (cid === EXT_CLUSTER) {
    const ijId = idByShort['ij-router-avato'];
    const ijName = ijId ? dispName(ijId) : 'ij-router-avato';
    let h = `<div class="p-kind">PARES L2 EXTERNOS · VISTOS PELO ${esc(peName.toUpperCase())}</div>`;
    h += `<h2 class="p-name">Externos<span class="p-full">${EXT_NODES.length} pares · 1 enlace físico cada</span></h2>`;
    h += `<div class="p-tags"><span class="tag dash">tracejados no grafo</span><span class="tag">subif VLAN</span></div>`;
    h += `<div class="p-note">Equipamentos que só aparecem como vizinhos do ${esc(peName)}. O segundo vizinho na mesma porta (vlan2249-Jave no ${esc(ijName)}) é subinterface, não enlace físico extra.</div>`;
    h += '<div class="p-actions"><button class="ctxbtn" data-act="externos-nodes">Mostrar como nós no grafo</button></div>';
    h += '<h3 class="p-h">Pares</h3>';
    for (const n of EXT_NODES) {
      const e = DATA.edges.find(x => (x.a === PE01 && x.b === n.id) || (x.b === PE01 && x.a === n.id));
      if (!e) continue;
      const links = e.links.map(l => {
        const pa = e.a === PE01 ? l.pa : l.pb, pb = e.a === PE01 ? l.pb : l.pa;
        return { ports: `${peName} ${pa} ↔ ${pb}`, meta: [l.speed, l.dup_port ? '2º vizinho na mesma porta' : 'um lado'].filter(Boolean).join(' · ') };
      });
      h += connHtml({ peerId: n.id, label: dispName(n.id), color: pal().unknown.bd, meta: `${e.n} enlace${e.n === 1 ? '' : 's'} · ${e.speed_text}`, links });
    }
    return h;
  }
  const c = clustersById.get(cid); if (!c) return '';
  const peerName = dispName(c.peer);
  const gs = DATA.groups.filter(g => g.cluster === c.id);
  let h = `<div class="p-kind">AGRUPAMENTO DE ENDPOINTS · HEURÍSTICO</div>`;
  h += `<h2 class="p-name">${esc(c.short)} · ${esc(peerName)}<span class="p-full">${c.is_srv ? 'servidores prováveis' : 'endpoints'} no ${esc(peerName)}</span></h2>`;
  h += '<div class="p-tags">';
  h += `<span class="tag amber">${c.ports} portas${c.is_srv ? ' NIC' : ''}</span><span class="tag">${c.groups} grupos</span>`;
  if (c.is_srv) h += `<span class="tag">${c.dual} dual-port + ${c.single} avulsas</span>`;
  else h += `<span class="tag">${esc(c.edge_sub)}</span>`;
  h += '</div>';
  h += `<div class="p-note">${c.is_srv
    ? `SRV = agrupamento provável de servidores no ${esc(peerName)}: NICs com MACs consecutivos (XOR 1) + mesmo modelo + mesmo peer = 1 grupo dual-port; demais = NIC avulsa. Confirme no inventário.`
    : `EP = endpoints vistos no ${esc(peerName)}: iLO/ALOM agrupado pelo Chassis ID (mesmo equipamento), NICs DCBX sem System Name, Emulex e AP Wi-Fi.`}</div>`;
  if (c.desc) h += `<table class="p-kv"><tr><th>Descrição das portas</th><td>${esc(c.desc)}</td></tr><tr><th>Ligado a</th><td>${esc(peerName)}</td></tr></table>`;
  h += `<div class="p-actions">` +
    (state.endpoints !== 'expanded'
      ? `<button class="ctxbtn primary" data-act="expand-endpoints">Expandir em ${c.groups} cartões</button>`
      : `<button class="ctxbtn" data-act="collapse-endpoints">Recolher em nó único</button>`) +
    `</div>`;
  h += `<h3 class="p-h">Grupos no ${esc(peerName)} (${c.groups})</h3>`;
  for (const g of gs) {
    const links = g.uplinks.map(u => ({ ports: u.peer_port, meta: u.mac }));
    h += connHtml({ peerId: g.id, label: g.id, color: groupStyle(g).bd, meta: `${groupTag(g)} · ${groupModel(g)}`, links });
  }
  return h;
}

function edgeHtml(key) {
  const e = DATA.edges.find(x => 'l2:' + x.id === key);
  if (!e) return '';
  const [top, bottom] = pairLabel(e);
  const topName = dispName(top.id), botName = dispName(bottom.id);
  const issues = [];
  if (e.subif) issues.push('Inclui 1 subinterface VLAN: o 2º vizinho está na mesma porta física do 1º (não é enlace físico extra).');
  if (!e.confirmed) issues.push('Visto em apenas um lado da amostra LLDP (linha tracejada no grafo).');
  if (!/G$/.test(e.speed_text) && !/×/.test(e.speed_text)) issues.push('Velocidade não informada no LLDP para este par.');
  let h = `<div class="p-kind">ENLACE L2 ${e.kinds.indexOf('firewall') >= 0 ? '· FIREWALL' : ''}</div>`;
  h += `<h2 class="p-name">${esc(topName)}<span class="arr" style="color:var(--muted);font-weight:400"> ↔ </span>${esc(botName)}</h2>`;
  h += '<div class="p-tags">';
  h += e.confirmed ? '<span class="tag solid">confirmado nos dois lados</span>' : '<span class="tag dash">visto em um lado só</span>';
  if (LATEST && e.last_seen !== LATEST) h += '<span class="tag dash">não visto na última coleta</span>';
  h += `<span class="tag amber">${e.n} enlace${e.n === 1 ? '' : 's'}</span>`;
  if (e.subif) h += '<span class="tag">subif VLAN</span>';
  h += '</div>';
  h += '<table class="p-kv">';
  h += `<tr><th>Enlaces</th><td>${e.n}${e.subif ? ' (1 físico + 1 subinterface)' : ''}</td></tr>`;
  h += `<tr><th>Velocidade</th><td>${esc(e.speed_text)}</td></tr>`;
  h += `<tr><th>LAG</th><td>${esc(e.lag_text || '—')}</td></tr>`;
  h += `<tr><th>Observado em</th><td>${esc(e.observed_in.map(id => dispName(id)).join(', ') || '—')}</td></tr>`;
  h += `<tr><th>Última coleta</th><td class="mono">${esc(e.last_seen || '—')}</td></tr>`;
  h += '</table>';
  h += issues.map(t => `<div class="p-note">${esc(t)}</div>`).join('');
  h += `<h3 class="p-h">Portas (${esc(topName)} ↔ ${esc(botName)})</h3>`;
  const links = e.links.map(l => {
    const aTop = e.a === top.id;
    const pa = aTop ? l.pa : l.pb, pb = aTop ? l.pb : l.pa;
    const lagId = aTop ? l.lag_a : l.lag_b;
    const meta = [l.speed || '', lagId ? 'LAG id ' + lagId : '', l.confirmed ? 'bidirecional' : 'um lado', l.dup_port ? '2º vizinho na mesma porta' : ''].filter(Boolean).join(' · ');
    return { ports: `${pa} ↔ ${pb}`, meta };
  });
  h += connHtml({ peerId: bottom.id, label: `${topName} ↔ ${botName}`, color: pal().edge.sel, meta: `${e.n} enlace${e.n === 1 ? '' : 's'}`, links });
  h += `<div class="p-actions"><button class="ctxbtn" data-goto-node="${esc(top.id)}">Abrir ${esc(topName)}</button><button class="ctxbtn" data-goto-node="${esc(bottom.id)}">Abrir ${esc(botName)}</button></div>`;
  return h;
}

function pathSectionHtml() {
  const pth = state.path, p = pth.paths[pth.idx];
  if (!p) return '';
  let h = '<div class="p-kind">CAMINHO L2 · MENOR NÚMERO DE SALTOS</div>';
  h += `<div class="path-head">${esc(dispName(pth.from))}<span class="arr">→</span>${esc(dispName(pth.to))}</div>`;
  h += `<div class="path-sub">${p.hops.length} salto${p.hops.length === 1 ? '' : 's'} · ${p.linksCount} enlace${p.linksCount === 1 ? '' : 's'} físico${p.linksCount === 1 ? '' : 's'} · ${pth.paths.length} caminho${pth.paths.length === 1 ? '' : 's'} mínimo${pth.paths.length === 1 ? '' : 's'}</div>`;
  if (pth.paths.length > 1) {
    h += '<div class="path-tabs">' + pth.paths.map((_, i) =>
      `<button class="pathtab ${i === pth.idx ? 'active' : ''}" data-pathtab="${i}">Caminho ${i + 1}</button>`).join('') + '</div>';
  }
  h += '<ol class="hops">';
  for (const hop of p.hops) {
    if (hop.endpoint) {
      const g = groupsById.get(hop.groupId); if (!g) continue;
      const peerName = esc(dispName(g.peer));
      const names = hop.side === 'from'
        ? `${esc(g.id)}<span class="arr">→</span>${peerName}`
        : `${peerName}<span class="arr">→</span>${esc(g.id)}`;
      const ports = g.uplinks.map(u => esc(`${u.peer_port} · MAC ${u.mac}`)).join('<br>');
      h += `<li class="hop"><div class="hop-nodes">${names}</div>` +
        `<div class="hop-meta">grupo de endpoint · ${esc(g.subtype_label)} · ${esc(groupModel(g))} · ${g.ports} porta${g.ports === 1 ? '' : 's'}</div>` +
        `<div class="hop-ports">${ports}</div></li>`;
      continue;
    }
    const e = hop.edge;
    const ports = e.links.map(l => esc(`${l.pa} ↔ ${l.pb}${l.speed ? ' · ' + l.speed : ''}${l.dup_port ? ' · 2º vizinho' : ''}`)).join('<br>');
    const meta = [`${e.n} enlace${e.n === 1 ? '' : 's'}`, e.speed_text, e.lag_text, e.confirmed ? '' : 'visto de um lado'].filter(Boolean).join(' · ');
    h += `<li class="hop"><div class="hop-nodes">${esc(dispName(hop.from))}<span class="arr">→</span>${esc(dispName(hop.to))}</div>` +
      `<div class="hop-meta">${esc(meta)}</div><div class="hop-ports">${ports}</div></li>`;
  }
  h += '</ol>';
  if (pth.paths.length > 1) h += '<div class="path-more">Clique em “Caminho N” para alternar o destaque no grafo. Todos têm o mesmo número de saltos.</div>';
  const toG = groupsById.get(pth.to), fromG = groupsById.get(pth.from);
  if ((toG || fromG) && state.endpoints === 'grouped') {
    const c = clustersById.get((toG || fromG).cluster);
    h += `<div class="path-more">Endpoint agrupado em <b>${esc(c.short)} · ${esc(dispName(c.peer))}</b> — abra o agrupamento ou use “Expandir” para ver o cartão individual.</div>`;
  }
  return h;
}

function renderPanel() {
  const panel = $('#panel'), title = $('#panelTitle'), body = $('#panelBody');
  const hasPath = !!(state.path && state.path.paths && state.path.paths.length);
  const sel = state.selected;
  if (!hasPath && !sel) { panel.classList.add('hidden'); return; }
  panel.classList.remove('hidden');
  let html = '';
  if (hasPath) {
    title.textContent = 'Caminho';
    html += pathSectionHtml();
    if (sel) html += '<hr class="p-divider">';
  }
  if (sel) {
    if (sel.type === 'edge') { if (!hasPath) title.textContent = 'Enlace'; html += edgeHtml(sel.id); }
    else if (sel.id === EDD_CLUSTER) {
      if (!hasPath) title.textContent = 'EDD';
      html += eddHtml();
    } else if (sel.type === 'cluster' || clustersById.has(sel.id) || sel.id === EXT_CLUSTER) {
      if (!hasPath) title.textContent = 'Agrupamento';
      html += clusterHtml(sel.id);
    } else if (groupsById.has(sel.id)) {
      if (!hasPath) title.textContent = sel.id;
      html += groupHtml(sel.id);
    } else {
      if (!hasPath) title.textContent = dispName(sel.id);
      html += nodeHtml(sel.id);
    }
  }
  body.innerHTML = html;
  body.scrollTop = 0;
}

function panelAction(act, arg) {
  if (act === 'expand-endpoints') {
    state.endpoints = 'expanded'; relayout();
    if (!state.selected) selectCluster(clusters[0].id);
    renderPanel();
  } else if (act === 'collapse-endpoints') {
    state.endpoints = 'grouped'; relayout();
    renderPanel();
  } else if (act === 'externos-nodes') {
    state.externos = 'nodes'; relayout(); renderPanel();
  } else if (act === 'expand-edd') {
    state.edd = 'expanded';
    state.selected = null;
    relayout();
    renderPanel();
    updateChrome();
    showToast('EDD expandido');
  } else if (act === 'collapse-edd') {
    state.edd = 'grouped';
    state.selected = { type: 'node', id: EDD_CLUSTER };
    relayout();
    renderPanel();
    updateChrome();
    showToast('EDD recolhido no grupo');
  } else if (act === 'clear-path') {
    clearPath();
  } else if (act === 'fit') {
    fitView();
  }
}
