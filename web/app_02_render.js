/* ====================================================================== *
 *  02 - render (SVG), view/zoom, destaque, forca e interacao no grafo
 * ====================================================================== */
function measure() { const r = svg.getBoundingClientRect(); W = r.width; H = r.height; }
function applyView() {
  viewport.setAttribute('transform', `translate(${view.x.toFixed(2)},${view.y.toFixed(2)}) scale(${view.k.toFixed(4)})`);
}
function visibleBounds() {
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const id of visibleNodeIds()) {
    const p = pos.get(id); if (!p) continue;
    const s = nodeSize(id);
    x0 = Math.min(x0, p.x - s.w / 2 - 14); x1 = Math.max(x1, p.x + s.w / 2 + 14);
    y0 = Math.min(y0, p.y - s.h / 2 - 14); y1 = Math.max(y1, p.y + s.h / 2 + 14);
  }
  frames.forEach(f => {
    x0 = Math.min(x0, f.x - 10); x1 = Math.max(x1, f.x + f.w + 10);
    y0 = Math.min(y0, f.y - 10); y1 = Math.max(y1, f.y + f.h + 10);
  });
  if (!isFinite(x0)) return { x0: 0, y0: 0, x1: 800, y1: 500 };
  return { x0, y0, x1, y1 };
}
function fitView() {
  measure();
  if (!W || !H) return;
  const b = visibleBounds();
  const bw = Math.max(50, b.x1 - b.x0), bh = Math.max(50, b.y1 - b.y0);
  const padL = 30, padR = 30, padT = 22, padB = 58;
  const availW = Math.max(120, W - padL - padR), availH = Math.max(120, H - padT - padB);
  const k = Math.max(0.2, Math.min(availW / bw, availH / bh, 1.12));
  view.k = k;
  view.x = padL + (availW - bw * k) / 2 - b.x0 * k;
  view.y = padT + (availH - bh * k) / 2 - b.y0 * k;
  applyView();
}
function zoomAt(cx, cy, factor) {
  const k2 = Math.max(0.2, Math.min(3.2, view.k * factor));
  const f = k2 / view.k;
  view.x = cx - (cx - view.x) * f;
  view.y = cy - (cy - view.y) * f;
  view.k = k2;
  applyView();
}
function centerNode(id) {
  const p = pos.get(id); if (!p) return;
  measure();
  view.k = Math.max(view.k, 0.92);
  view.x = W / 2 - p.x * view.k;
  view.y = H / 2 - p.y * view.k;
  applyView();
}

/* ---------- destaque (caminho / selecao / busca) ---------- */
function getHighlight() {
  const h = {
    active: false, pathEdges: new Set(), pathNodes: new Map(), pathEndpoints: [], endGroup: null,
    selNode: null, selEdge: null, selEdgeNodes: new Set(), selCluster: null, selGroup: null, search: state.searchHits,
  };
  if (state.path && state.path.paths && state.path.paths[state.path.idx]) {
    const p = state.path.paths[state.path.idx];
    h.active = true;
    for (const hop of p.hops) {
      if (hop.core) {
        h.pathEdges.add('l2:' + hop.edge.id);
        h.pathNodes.set(hop.from, 'mid'); h.pathNodes.set(hop.to, 'mid');
      } else if (hop.endpoint) {
        const g = groupsById.get(hop.groupId); if (!g) continue;
        h.pathNodes.set(g.peer, 'mid');
        h.pathEdges.add('cl:' + g.cluster);
        const role = hop.side === 'from' ? 'start' : 'end';
        if (state.endpoints === 'expanded') {
          h.pathNodes.set(g.id, role);
          h.pathEndpoints.push({ peer: g.peer, group: g.id, side: hop.side });
        } else if (state.endpoints === 'grouped') {
          h.pathNodes.set(g.cluster, role);
        }
        h.endGroup = g.id;
      }
    }
    const fromId = state.path.from, toId = state.path.to;
    if (fromId) {
      const sn = groupsById.has(fromId) ? (state.endpoints === 'expanded' ? fromId : groupsById.get(fromId).cluster) : fromId;
      if (isVisible(sn)) h.pathNodes.set(sn, 'start');
    }
    if (toId) {
      const en = groupsById.has(toId) ? (state.endpoints === 'expanded' ? toId : groupsById.get(toId).cluster) : toId;
      if (isVisible(en)) h.pathNodes.set(en, 'end');
    }
  }
  const sel = state.selected;
  if (sel) {
    if (sel.type === 'node') h.selNode = sel.id;
    else if (sel.type === 'edge') {
      h.selEdge = sel.id;
      if (sel.id.indexOf('l2:') === 0) {
        const e = DATA.edges.find(x => 'l2:' + x.id === sel.id);
        if (e) { h.selEdgeNodes.add(e.a); h.selEdgeNodes.add(e.b); }
      } else if (sel.id.indexOf('cl:') === 0) {
        const cid = sel.id.slice(3);
        const c = clustersById.get(cid);
        if (c) { h.selEdgeNodes.add(c.peer); h.selEdgeNodes.add(cid); }
        else if (cid === EXT_CLUSTER) { h.selEdgeNodes.add(PE01); h.selEdgeNodes.add(EXT_CLUSTER); }
      }
    } else if (sel.type === 'cluster') {
      h.selCluster = sel.id;
      const c = clustersById.get(sel.id);
      if (c) h.selNode = c.peer;
    }
  }
  return h;
}

/* ---------- segmentos visiveis ---------- */
function buildSegments() {
  const segs = [];
  for (const e of DATA.edges) {
    if (!isEdgeVisible(e)) continue;
    segs.push({ key: 'l2:' + e.id, type: 'l2', a: e.a, b: e.b, data: e, label: e.label });
  }
  if (state.externos === 'collapsed' && PE01) {
    segs.push({ key: 'cl:' + EXT_CLUSTER, type: 'cluster', a: PE01, b: EXT_CLUSTER, ext: true, label: EXT_NODES.length + ' pares externos' });
  }
  for (const c of clusters) {
    if (state.endpoints === 'grouped') {
      segs.push({ key: 'cl:' + c.id, type: 'cluster', a: c.peer, b: c.id, data: c, label: c.edge_label });
    } else if (state.endpoints === 'expanded' && state.layout === 'fabric') {
      const f = frames.get(c.id); if (!f) continue;
      segs.push({ key: 'cl:' + c.id, type: 'cluster', a: c.peer, b: c.id, data: c, anchor: { x: f.anchorX, y: f.y }, expanded: true, label: null });
    } else if (state.endpoints === 'expanded') {
      for (const g of DATA.groups) if (g.cluster === c.id) {
        segs.push({ key: 'grp:' + g.id, type: 'group', a: c.peer, b: g.id, data: g, label: null });
      }
    }
  }
  if (state.edd === 'grouped' && EDD_IDS.size) {
    const agg = new Map();
    for (const e of DATA.edges) {
      const ae = nodesById.get(e.a), be = nodesById.get(e.b);
      const aEdd = !!(ae && ae.edd), bEdd = !!(be && be.edd);
      if (aEdd === bEdd) continue;
      const peer = aEdd ? e.b : e.a;
      if (!isVisible(peer)) continue;
      let rec = agg.get(peer);
      if (!rec) { rec = { count: 0, devs: new Set() }; agg.set(peer, rec); }
      rec.count += (e.n || 1);
      rec.devs.add(aEdd ? e.a : e.b);
    }
    for (const [peer, rec] of agg) {
      segs.push({ key: 'edd:' + peer, type: 'edd', a: peer, b: EDD_CLUSTER,
        label: `${rec.count} enlace${rec.count === 1 ? '' : 's'}`, data: { links: rec.count, devs: rec.devs.size } });
    }
  }
  return segs;
}

/* ---------- desenho: frames (endpoints individuais) ---------- */
function renderFrameLayer(hl) {
  frameLayer.textContent = '';
  if (state.layout !== 'fabric' || state.endpoints !== 'expanded') return;
  const P = pal();
  frames.forEach(f => {
    const c = f.data;
    svgEl('rect', {
      x: f.x, y: f.y, width: f.w, height: f.h, rx: 14, fill: P.frame.fill, 'fill-opacity': P.frame.fillOp,
      stroke: P.frame.stroke, 'stroke-opacity': P.frame.strokeOp, 'stroke-width': 1.3, 'stroke-dasharray': '7 5',
    }, frameLayer);
    const g = svgEl('g', { class: 'frame-title', style: 'cursor:pointer' }, frameLayer);
    svgEl('rect', { x: f.x, y: f.y, width: f.w, height: f.headH, rx: 12, fill: 'transparent' }, g);
    const totalPorts = c.ports;
    const head = c.is_srv
      ? `${c.short} · ${c.groups} grupos de servidores no ${dispName(c.peer)}`
      : `${c.short} · ${c.groups} grupos de endpoints no ${dispName(c.peer)}`;
    const tail = ` — ${totalPorts} portas${c.is_srv ? ' NIC' : ''} · clique para resumo`;
    svgText(g, f.x + 14, f.y + 18, head, { size: 11, weight: 700, fill: P.t.frameTitle });
    const hw = head.length * 11 * 0.56 + 14;
    svgText(g, f.x + 14 + hw, f.y + 18, tail, { size: 9, fill: P.t.frameTail });
    g.addEventListener('pointerdown', ev => ev.stopPropagation());
    g.addEventListener('click', ev => {
      ev.stopPropagation();
      if (state.mode === 'paths') return;
      selectCluster(c.id);
    });
  });
}

/* ---------- desenho: enlaces ---------- */
function activateSegment(seg) {
  if (state.mode === 'paths') return;
  if (seg.type === 'l2') selectEdge(seg.key);
  else if (seg.ext) selectNode(EXT_CLUSTER);
  else if (seg.type === 'edd') selectNode(EDD_CLUSTER);
  else if (seg.type === 'cluster') selectCluster(seg.data.id, { keep: !!seg.expanded });
  else if (seg.type === 'group') selectNode(seg.data.id);
}
function renderEdgeLayer(segs, hl) {
  edgeLayer.textContent = '';
  const P = pal();
  const drawn = [];
  for (const seg of segs) {
    const A = pos.get(seg.a), B = seg.anchor ? seg.anchor : pos.get(seg.b);
    if (!A || !B) continue;
    let stroke = P.edge.l2, width = 1.6, dash = null, op = 1;
    if (seg.type === 'l2') {
      if (seg.data.confirmed) { stroke = P.edge.l2ok; width = 2.0; }
      else { stroke = P.edge.l2; width = 1.5; dash = '5 4'; }
    } else if (seg.type === 'cluster') { stroke = P.edge.cluster; width = 1.8; dash = '6 4'; }
    else if (seg.type === 'edd') { stroke = P.edge.cluster; width = 1.9; dash = '7 4'; }
    else if (seg.type === 'group') { stroke = P.edge.group; width = 1.15; dash = '3 3'; }

    const isPath = hl.active && hl.pathEdges.has(seg.key);
    const isSel = (hl.selEdge === seg.key) ||
      (hl.selCluster && seg.type === 'cluster' && seg.data && seg.data.id === hl.selCluster);
    const touchesSel = hl.selNode && (seg.a === hl.selNode || seg.b === hl.selNode) && seg.type !== 'group';
    if (hl.active) {
      if (isPath) { stroke = P.edge.path; width = 4.2; dash = seg.type === 'l2' ? (seg.data.confirmed ? null : '6 4') : '7 4'; }
      else op = 0.14;
    } else if (isSel) {
      stroke = P.edge.sel; width = seg.type === 'l2' ? 3.4 : 3.2; if (dash) dash = '7 4';
    } else if (touchesSel) {
      stroke = P.edge.sel; width = Math.max(width, 2.6);
    } else if (hl.selNode || hl.selEdge || hl.selCluster) {
      op = 0.28;
    }
    if (hl.search && hl.search.size) {
      const hit = hl.search.has(seg.a) || hl.search.has(seg.b);
      if (!hit && !(hl.active && isPath)) op = Math.min(op, 0.14);
    }
    const d = `M${A.x.toFixed(1)},${A.y.toFixed(1)} L${B.x.toFixed(1)},${B.y.toFixed(1)}`;
    svgEl('path', {
      d, fill: 'none', stroke, 'stroke-width': width, 'stroke-linecap': 'round',
      'stroke-dasharray': dash, opacity: op,
    }, edgeLayer);
    drawn.push({ seg, A, B, isPath, op });
  }

  // linhas de destaque de endpoint (peer -> grupo) no modo expandido
  if (hl.pathEndpoints.length) {
    for (const pe of hl.pathEndpoints) {
      const A = pos.get(pe.peer), B = pos.get(pe.group);
      if (!A || !B) continue;
      svgEl('path', {
        d: `M${A.x},${A.y} L${B.x},${B.y}`, fill: 'none', stroke: P.edge.path, 'stroke-width': 4.2, 'stroke-linecap': 'round',
      }, edgeLayer);
    }
  }
  if (hl.selNode && groupsById.has(hl.selNode) && !hl.active) {
    const g = groupsById.get(hl.selNode), A = pos.get(g.peer), B = pos.get(hl.selNode);
    if (A && B) svgEl('path', {
      d: `M${A.x},${A.y} L${B.x},${B.y}`, fill: 'none', stroke: P.edge.sel, 'stroke-width': 2.8,
      'stroke-dasharray': '5 4', 'stroke-linecap': 'round',
    }, edgeLayer);
  }

  // areas de clique
  for (const dr of drawn) {
    const { seg, A, B } = dr;
    const hit = svgEl('path', {
      d: `M${A.x},${A.y} L${B.x},${B.y}`, fill: 'none', stroke: 'transparent', 'stroke-width': 16,
      'stroke-linecap': 'round', class: 'e-hit', style: 'cursor:pointer',
      'data-seg': seg.key, 'data-a': seg.a, 'data-b': seg.b,
    }, edgeLayer);
    hit.addEventListener('pointerdown', ev => ev.stopPropagation());
    hit.addEventListener('click', ev => { ev.stopPropagation(); activateSegment(seg); });
  }

  // rotulos
  if (state.showEdgeLabels) {
    for (const dr of drawn) {
      const { seg, A, B, isPath, op } = dr;
      if (!seg.label) continue;
      if (hl.active && !isPath) continue;
      let lop = op;
      if (hl.search && hl.search.size) {
        const hit = hl.search.has(seg.a) || hl.search.has(seg.b);
        if (!hit && !isPath) lop = 0.18;
      }
      const mx = (A.x + B.x) / 2, my = (A.y + B.y) / 2;
      const fs = 9.4, fsW = seg.label.length * fs * 0.57 + 18, fh = 18.5;
      const g = svgEl('g', { class: 'e-label', opacity: lop, style: 'cursor:pointer', 'data-seg': seg.key }, edgeLayer);
      g.addEventListener('pointerdown', ev => ev.stopPropagation());
      g.addEventListener('click', ev => { ev.stopPropagation(); activateSegment(seg); });
      svgEl('rect', {
        x: mx - fsW / 2, y: my - fh / 2, width: fsW, height: fh, rx: 9.2,
        fill: P.label.bg, 'fill-opacity': P.label.bgOp, stroke: isPath ? P.label.pathBd : P.label.bd, 'stroke-width': isPath ? 1.4 : 1,
      }, g);
      const t = svgText(g, mx, my + 3.2, seg.label, {
        size: fs, weight: 600, fill: isPath ? P.label.pathText : P.label.text, anchor: 'middle',
      });
      if (seg.data && seg.data.subif) t.setAttribute('fill', isPath ? P.label.pathText : P.label.subif);
    }
  }
}

/* ---------- desenho: nos ---------- */
function drawNode(id, hl) {
  const size = nodeSize(id), p = pos.get(id);
  if (!p) return null;
  const col = nodeColors(id);
  const P = pal();
  const isGroup = groupsById.has(id), isCluster = clustersById.has(id), isExtCluster = id === EXT_CLUSTER;
  const isEdd = id === EDD_CLUSTER;
  const n = nodesById.get(id) || null;
  const c = isCluster ? clustersById.get(id) : null;
  const gr = isGroup ? groupsById.get(id) : null;
  const w = size.w, h = size.h;

  let op = 1, strokeOverride = null, sw = 1.5;
  const role = hl.active ? hl.pathNodes.get(id) : null;
  if (role === 'start') { strokeOverride = P.edge.start; sw = 2.8; }
  else if (role === 'end') { strokeOverride = P.edge.end; sw = 2.8; }
  else if (role === 'mid' && hl.active) { strokeOverride = P.edge.mid; sw = 2.2; }
  else if (hl.active) op = 0.26;
  if (hl.selNode === id || hl.selCluster === id) { strokeOverride = P.edge.sel; sw = 2.9; }
  if (!hl.active && hl.selEdge && hl.selEdgeNodes.has(id)) { strokeOverride = P.edge.sel; sw = 2.6; }
  if (hl.search && hl.search.size && !hl.search.has(id) && !role) op = Math.min(op, 0.18);

  const g = svgEl('g', { class: 'n-card', 'data-id': id });
  g.setAttribute('transform', `translate(${(p.x - w / 2).toFixed(2)},${(p.y - h / 2).toFixed(2)})`);
  if (op < 1) g.setAttribute('opacity', op);
  if (isEdd) {
    const tip = svgEl('title', {}, g);
    tip.textContent = `EDD · ${EDD_IDS.size} equipamentos (endpoints de clientes)`;
  } else if (isGroup) {
    const gg = groupsById.get(id);
    const tip = svgEl('title', {}, g);
    tip.textContent = `${gg.id} · ${gg.subtype_label} · ${groupModel(gg)}\nMAC(s): ${gg.macs.join(', ')}\nPortas no ${dispName(gg.peer)}: ${gg.uplinks.map(u => u.peer_port).join(', ')}`;
  } else if (n) {
    const tip = svgEl('title', {}, g);
    const vis = dispName(n.id), raw = hostAliases[n.id] ? ` (${n.short})` : '';
    tip.textContent = `${vis}${raw}${n.name && n.name !== n.short ? ' — ' + n.name : ''}\n${n.edd ? 'EDD · endpoint de cliente\n' : ''}${[n.vendor, n.model].filter(Boolean).join(' ')}\n${n.ips.join(', ') || 'sem IP'}`;
  }
  if (role === 'start' || role === 'end') {
    svgEl('rect', { x: -4.5, y: -4.5, width: w + 9, height: h + 9, rx: 13, fill: 'none', stroke: strokeOverride, 'stroke-opacity': 0.25, 'stroke-width': 5 }, g);
  }
  svgEl('rect', {
    x: 0, y: 0, width: w, height: h, rx: 10, fill: col.bg,
    stroke: strokeOverride || col.bd, 'stroke-width': sw,
    'stroke-dasharray': (isCluster || isExtCluster || isEdd) ? '6 4' : null,
  }, g);
  if (isEdd) {
    svgText(g, 11, 18, `EDD · ${EDD_IDS.size} equipamentos`, { size: 11.2, weight: 700, fill: P.t.cTitle });
    svgText(g, 11, 32, 'endpoints de clientes', { size: 8.6, fill: P.t.c1 });
    svgText(g, 11, 45, 'clique para resumo ›', { size: 7.6, fill: P.t.link, weight: 600 });
  } else if (isGroup) {
    svgText(g, 9, 15.5, gr.id, { size: 10.4, weight: 700, fill: P.t.title });
    svgText(g, w - 8, 15, trunc(groupTag(gr), 52, 7.1), { size: 7.1, fill: P.t.role, anchor: 'end' });
    const macs = gr.macs.length > 1 ? gr.macs[0] + ' +' + (gr.macs.length - 1) : gr.macs[0];
    svgText(g, 9, 28.5, trunc(macs || '—', w - 18, 7.6), { size: 7.6, mono: true, fill: P.t.thirdMono });
    svgText(g, 9, 40.5, trunc(`${groupModel(gr)} · ${gr.ports} porta${gr.ports > 1 ? 's' : ''}`, w - 16, 7.9), { size: 7.9, fill: P.t.sub });
  } else if (isCluster) {
    const head = c.is_srv ? `SRV · servidores no ${dispName(c.peer)}` : `EP · endpoints no ${dispName(c.peer)}`;
    svgText(g, 11, 19, trunc(head, w - 22, 11.4), { size: 11.4, weight: 700, fill: P.t.cTitle });
    svgText(g, 11, 33, trunc(c.lines[0], w - 22, 8.9), { size: 8.9, weight: 600, fill: P.t.c1 });
    svgText(g, 11, 46, trunc(c.lines[1], w - 22, 8.1), { size: 8.1, fill: P.t.c2 });
    svgText(g, 11, 56, 'ver grupos ›', { size: 7.2, fill: P.t.link, weight: 600 });
  } else if (isExtCluster) {
    svgText(g, 11, 18, `EXTERNOS · ${EXT_NODES.length} pares`, { size: 11.2, weight: 700, fill: P.t.ext1 });
    svgText(g, 11, 31, `vistos só pelo ${dispName(PE01)}`, { size: 8.6, fill: P.t.ext2 });
    svgText(g, 11, 43, '1 enlace L2 cada · tracejado', { size: 8.1, fill: P.t.ext3 });
  } else if (n && n.type === 'external') {
    svgText(g, 10, 18, trunc(dispName(n.id), w - 18, 11), { size: 11, weight: 700, fill: P.t.title });
    const modelTxt = [n.vendor, shortModel(n.model)].filter(Boolean).join(' ') || 'sem System description';
    svgText(g, 10, 31, trunc(modelTxt, w - 18, 8.1), { size: 8.1, fill: P.t.sub });
    svgText(g, 10, 42, trunc(n.ips.join(', ') || 'IP não informado', w - 18, 7.7), { size: 7.7, mono: !!n.ips.length, fill: n.ips.length ? P.t.third : P.t.muted });
  } else if (n) {
    const irf = n.irf && n.irf.length;
    const roleTxt = kindLabel(n).toUpperCase();
    svgText(g, 10, 14, trunc(roleTxt, w - 20 - (irf ? 30 : 0), 6.8), { size: 6.8, weight: 700, fill: P.t.role, ls: '.35' });
    svgText(g, 10, 30, trunc(dispName(n.id), w - 20, 12.6), { size: 12.6, weight: 700, fill: P.t.title });
    const sub = [n.vendor, shortModel(n.model)].filter(Boolean).join(' ') || 'modelo não informado';
    svgText(g, 10, 43, trunc(sub, w - 20, 8.4), { size: 8.4, fill: P.t.sub });
    const hasIp = n.ips && n.ips.length;
    svgText(g, 10, 55.5, trunc(hasIp ? n.ips.join(' · ') : 'sem IP no LLDP', w - 20, 8.0), { size: 8.0, mono: !!hasIp, fill: hasIp ? P.t.third : P.t.muted });
    if (irf) {
      svgEl('rect', { x: w - 38, y: 6, width: 30, height: 12.5, rx: 6.2, fill: P.irf.bg, stroke: P.irf.bd, 'stroke-width': 1 }, g);
      svgText(g, w - 23, 15, 'IRF', { size: 6.4, weight: 700, fill: P.irf.text, anchor: 'middle' });
    }
  }
  g.addEventListener('pointerdown', ev => startNodeDrag(ev, id));
  return g;
}

function renderNodeLayer(hl) {
  nodeLayer.textContent = '';
  for (const id of visibleNodeIds()) {
    const el = drawNode(id, hl);
    if (el) nodeLayer.appendChild(el);
  }
}
function updateNodeElPositions() {
  for (const el of Array.from(nodeLayer.children)) {
    const id = el.getAttribute('data-id'); const p = pos.get(id); if (!p) continue;
    const s = nodeSize(id);
    el.setAttribute('transform', `translate(${(p.x - s.w / 2).toFixed(2)},${(p.y - s.h / 2).toFixed(2)})`);
  }
}

function render() {
  measure();
  computeFrames();
  const hl = getHighlight();
  renderFrameLayer(hl);
  renderEdgeLayer(buildSegments(), hl);
  renderNodeLayer(hl);
  applyView();
  if (typeof updateHint === 'function') updateHint();
}

/* ---------- layout / forca ---------- */
function relayout(opts) {
  opts = opts || {};
  stopForce();
  sim.pinned = null;
  pos.clear();
  const P = fabricPositions();
  for (const k in P) pos.set(k, { x: P[k].x, y: P[k].y });
  // selecao/caminho que ficaram invisiveis
  if (state.selected) {
    const sid = state.selected.id.replace(/^l2:/, 'l2:');
    let hiddenSel = false;
    if (state.selected.type === 'node' && !isVisible(sid)) hiddenSel = true;
    if (state.selected.type === 'cluster' && state.endpoints !== 'grouped' && state.endpoints !== 'expanded') hiddenSel = true;
    if (hiddenSel) state.selected = null;
  }
  const pathNeedsEdd = !!(state.path && state.path.paths.some(p => p.nodeIds.some(id => EDD_IDS.has(id))));
  if (state.path && (state.endpoints === 'hidden' || (pathNeedsEdd && state.edd !== 'expanded'))) state.path = null;
  computeFrames();
  if (state.layout === 'force') startForce();
  else {
    measure();
    if (opts.fit !== false) fitView();
    render();
    if (typeof renderPanel === 'function') renderPanel();
  }
}

let sim = { raf: null, alpha: 0, pinned: null };
function stopForce() { if (sim.raf) { cancelAnimationFrame(sim.raf); sim.raf = null; } }
function nodeRadius(id) { const s = nodeSize(id); return Math.sqrt(s.w * s.w + s.h * s.h) / 2; }
function startForce(alphaInit) {
  stopForce();
  measure();
  const ids = visibleNodeIds().filter(id => pos.has(id));
  if (!ids.length) { render(); return; }
  const idx = new Map(); ids.forEach((id, i) => idx.set(id, i));
  const n = ids.length;
  const rad = ids.map(nodeRadius);
  const springs = [];
  const addSpring = (a, b, mult) => {
    if (!idx.has(a) || !idx.has(b) || a === b) return;
    const i = idx.get(a), j = idx.get(b);
    springs.push([i, j, (rad[i] + rad[j]) * (mult || 1.42)]);
  };
  for (const e of DATA.edges) if (isEdgeVisible(e)) addSpring(e.a, e.b, 1.65);
  if (state.externos === 'collapsed' && PE01) addSpring(PE01, EXT_CLUSTER, 1.5);
  if (state.edd === 'grouped' && EDD_IDS.size) {
    for (const e of DATA.edges) {
      const ae = nodesById.get(e.a), be = nodesById.get(e.b);
      if (!!(ae && ae.edd) !== !!(be && be.edd)) addSpring(EDD_CLUSTER, ae && ae.edd ? e.b : e.a, 1.45);
    }
  }
  for (const c of clusters) {
    if (state.endpoints === 'grouped') addSpring(c.peer, c.id, 1.45);
    if (state.endpoints === 'expanded') for (const g of DATA.groups) if (g.cluster === c.id) addSpring(c.peer, g.id, 1.25);
  }
  let cx = 0, cy = 0;
  ids.forEach(id => { const p = pos.get(id); cx += p.x; cy += p.y; });
  cx /= n; cy /= n;
  const vel = new Float64Array(n * 2);
  const fx = new Float64Array(n), fy = new Float64Array(n);
  sim.alpha = alphaInit == null ? 1 : alphaInit;
  function tick() {
    sim.raf = null;
    for (let it = 0; it < 2; it++) {
      fx.fill(0); fy.fill(0);
      for (let i = 0; i < n; i++) {
        const a = pos.get(ids[i]);
        for (let j = i + 1; j < n; j++) {
          const b = pos.get(ids[j]);
          let dx = b.x - a.x, dy = b.y - a.y;
          let d2 = dx * dx + dy * dy;
          if (d2 < 0.01) { dx = Math.random() - 0.5; dy = Math.random() - 0.5; d2 = dx * dx + dy * dy || 0.01; }
          const d = Math.sqrt(d2);
          const minD = (rad[i] + rad[j]) + 80;
          let f;
          if (d < minD) f = (minD - d) * 0.62 + 1200 / d2;
          else f = 42000 / d2;
          const ux = dx / d, uy = dy / d;
          fx[i] -= ux * f; fy[i] -= uy * f;
          fx[j] += ux * f; fy[j] += uy * f;
        }
      }
      for (const s of springs) {
        const a = pos.get(ids[s[0]]), b = pos.get(ids[s[1]]);
        const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy) || 1;
        const f = (d - s[2]) * 0.02;
        fx[s[0]] += dx / d * f; fy[s[0]] += dy / d * f;
        fx[s[1]] -= dx / d * f; fy[s[1]] -= dy / d * f;
      }
      for (let i = 0; i < n; i++) {
        const p = pos.get(ids[i]);
        fx[i] += (cx - p.x) * 0.018;
        fy[i] += (cy - p.y) * 0.018;
      }
      for (let i = 0; i < n; i++) {
        const id = ids[i];
        if (sim.pinned === id) { vel[i * 2] = 0; vel[i * 2 + 1] = 0; continue; }
        let vx = (vel[i * 2] + fx[i] * sim.alpha) * 0.68, vy = (vel[i * 2 + 1] + fy[i] * sim.alpha) * 0.68;
        vx = Math.max(-16, Math.min(16, vx)); vy = Math.max(-16, Math.min(16, vy));
        vel[i * 2] = vx; vel[i * 2 + 1] = vy;
        const p = pos.get(ids[i]); p.x += vx; p.y += vy;
      }
      sim.alpha *= 0.974;
    }
    updateNodeElPositions();
    computeFrames();
    if (state.endpoints === 'expanded' && state.layout === 'force') renderFrameLayer(getHighlight());
    renderEdgeLayer(buildSegments(), getHighlight());
    if (sim.alpha > 0.035) sim.raf = requestAnimationFrame(tick);
    else { sim.raf = null; fitView(); render(); if (typeof renderPanel === 'function') renderPanel(); }
  }
  render();
  sim.raf = requestAnimationFrame(tick);
}

/* ---------- interacao: pan / zoom / drag ---------- */
let drag = null;
function startNodeDrag(ev, id) {
  if (ev.button !== 0 && ev.pointerType === 'mouse') return;
  const p = pos.get(id); if (!p) return;
  ev.stopPropagation();
  drag = { type: 'node', id, startX: ev.clientX, startY: ev.clientY, origX: p.x, origY: p.y, moved: false };
  try { svg.setPointerCapture(ev.pointerId); } catch (e) { /* noop */ }
  if (sim.raf) { stopForce(); sim.pinned = id; }
  closeSearchResults();
}
function onSvgPointerDown(ev) {
  if (ev.button !== 0 && ev.pointerType === 'mouse') return;
  const t = ev.target;
  if (t && t.closest && (t.closest('.n-card') || t.closest('.e-hit') || t.closest('.frame-title'))) return;
  drag = { type: 'pan', startX: ev.clientX, startY: ev.clientY, origX: view.x, origY: view.y, moved: false };
  svg.classList.add('dragging');
  try { svg.setPointerCapture(ev.pointerId); } catch (e) { /* noop */ }
  closeSearchResults();
}
function onPointerMove(ev) {
  if (!drag) return;
  const dx = ev.clientX - drag.startX, dy = ev.clientY - drag.startY;
  if (!drag.moved && Math.hypot(dx, dy) > 3) drag.moved = true;
  if (drag.type === 'pan') {
    if (!drag.moved) return;
    view.x = drag.origX + dx; view.y = drag.origY + dy; applyView();
  } else if (drag.moved) {
    const p = pos.get(drag.id);
    p.x = drag.origX + dx / view.k; p.y = drag.origY + dy / view.k;
    computeFrames(); updateNodeElPositions();
    renderEdgeLayer(buildSegments(), getHighlight());
  }
}
function onPointerUp(ev) {
  if (!drag) return;
  const d = drag; drag = null;
  svg.classList.remove('dragging');
  try { svg.releasePointerCapture(ev.pointerId); } catch (e) { /* noop */ }
  if (d.type === 'node') {
    sim.pinned = null;
    if (!d.moved) handleNodeClick(d.id);
    else if (state.layout === 'force') startForce(0.22);
  }
}
function handleNodeClick(id) {
  if (state.mode === 'paths') { assignPathField(id); return; }
  if (clustersById.has(id)) selectCluster(id);
  else selectNode(id);
}
