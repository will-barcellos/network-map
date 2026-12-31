#!/usr/bin/env python3
"""
build_web.py - gera a interface interativa (estilo Topolograph) a partir de out/topology.json.

Uso:
    python3 build_web.py out/topology.json --out out/index.html

O HTML gerado e autocontido (CSS + JS + dados embutidos): funciona aberto direto
(file://) ou servido por qualquer servidor estatico (`python3 -m http.server`).
"""
import argparse
import json
import sys
from collections import Counter, OrderedDict
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import parse_lldp as P  # noqa: E402

WEB_DIR = HERE / 'web'

SUBTYPE_LABEL = {
    'nic': 'NIC',
    'alom': 'iLO/ALOM',
    'dcbx': 'NIC DCBX',
    'emulex': 'Emulex',
    'ap': 'AP Wi-Fi',
}


def _node_layer(sid):
    if sid in P.EXTERNOS:
        return 'external'
    if sid in P.BORDER_TOP:
        return 'border'
    if sid in (P.PE01, P.M13):
        return 'spine'
    return 'leaf'


def _speed_text(grp, n):
    speeds = []
    for e in grp:
        if e['speed'] and e['speed'] not in speeds:
            speeds.append(e['speed'])
    if not speeds:
        return '%d enlace%s' % (n, '' if n == 1 else 's')
    if len(speeds) == 1:
        return ('%d×%s' % (n, speeds[0])) if n > 1 else speeds[0]
    return '%d enlaces' % n


def _lag_by_side(e):
    out = {}
    for dev, info in (e.get('lag') or {}).items():
        if (info.get('enabled') or '').lower() == 'yes' and info.get('id'):
            out[dev] = info['id']
    return out


def _nic_desc_summary(topo, peer):
    c = Counter()
    for e in topo['edges']:
        if e['kind'] != 'nic':
            continue
        nid = e['a'] if topo['devices'][e['a']]['is_nic'] else e['b']
        p = e['b'] if nid == e['a'] else e['a']
        if p != peer:
            continue
        d = (e.get('nic_desc') or '').strip()
        if d.startswith('NIC '):
            d = d[4:]
        d = d.replace(' Unknown', '')
        c[d or '(sem descrição)'] += 1
    order = sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))
    return ' · '.join('%s %d' % (d, n) for d, n in order)


def build_model(topo):
    devs, edges, groups = topo['devices'], topo['edges'], topo['servers_guess']

    # ---- nos de rede -------------------------------------------------------
    irf = {}
    for e in edges:
        if e['kind'] == 'stack':
            irf.setdefault(e['a'], []).append(
                {'pa': e['a_port_short'], 'pb': e['b_port_short'], 'confirmed': e['confirmed']})

    nodes = []
    for sid, d in devs.items():
        if d['is_nic']:
            continue
        layer = _node_layer(sid)
        notes = []
        if d.get('note'):
            notes.append(d['note'])
        if sid in P.DEV_NOTE:
            notes.append(P.DEV_NOTE[sid])
        if layer == 'external':
            role = 'PAR L2 EXTERNO · PE01'
        else:
            role = P.ROLE.get(sid, '')
        nodes.append(OrderedDict([
            ('id', sid),
            ('short', P.short_dev(sid)),
            ('name', d['name']),
            ('type', 'external' if layer == 'external' else 'device'),
            ('layer', layer),
            ('kind', d['kind']),
            ('vendor', d.get('vendor') or ''),
            ('model', d.get('model') or ''),
            ('ips', d.get('mgmt_ips') or []),
            ('role', role),
            ('edd', bool(P.is_edd_device(topo, sid))),
            ('notes', notes),
            ('irf', irf.get(sid, [])),
            ('mac', d.get('mac') or ''),
            ('last_seen', d.get('last_seen') or ''),
        ]))

    order = list(P.BORDER_TOP) + [P.PE01, P.M13] + list(P.LEAF_ORDER) + [P.FGT100, P.SWFARM] + list(P.EXTERNOS)
    rank = {sid: i for i, sid in enumerate(order)}
    nodes.sort(key=lambda n: (rank.get(n['id'], 999), n['short']))

    # ---- enlaces L2 agregados por par -------------------------------------
    by_pair = OrderedDict()
    for e in edges:
        if e['kind'] not in ('infra', 'firewall'):
            continue
        key = tuple(sorted((e['a'], e['b'])))
        by_pair.setdefault(key, []).append(e)

    pair_edges = []
    for i, ((x, y), grp) in enumerate(by_pair.items(), 1):
        links, seen = [], {}
        subif = False
        for e in grp:
            if e['a'] == x:
                pa, pb, da, db = e['a_port_short'], e['b_port_short'], e['a_port'], e['b_port']
            else:
                pa, pb, da, db = e['b_port_short'], e['a_port_short'], e['b_port'], e['a_port']
            dup = False
            kx, ky = (x, P.canon_port(da)), (y, P.canon_port(db))
            seen[kx] = seen.get(kx, 0) + 1
            seen[ky] = seen.get(ky, 0) + 1
            if seen[kx] > 1 or seen[ky] > 1:
                dup, subif = True, True
            lag = _lag_by_side(e)
            links.append(OrderedDict([
                ('pa', pa), ('pb', pb),
                ('speed', e.get('speed') or ''),
                ('speed_mbps', e.get('speed_mbps')),
                ('confirmed', bool(e['confirmed'])),
                ('status', e['status']),
                ('lag_a', lag.get(x, '')),
                ('lag_b', lag.get(y, '')),
                ('dup_port', dup),
                ('kind', e['kind']),
                ('last_seen', e.get('last_seen') or ''),
            ]))
        n = len(links)
        speed_text = _speed_text(grp, n)
        label = ('1 enlace + subif' if n == 2 else '%d enlaces + subif' % (n - 1)) if subif else speed_text
        pair_edges.append(OrderedDict([
            ('id', 'p%d' % i),
            ('kind', 'l2'),
            ('kinds', sorted({e['kind'] for e in grp})),
            ('a', x), ('b', y),
            ('confirmed', all(bool(e['confirmed']) for e in grp)),
            ('status', 'bidirecional' if all(bool(e['confirmed']) for e in grp) else 'um-lado'),
            ('subif', subif),
            ('n', n),
            ('speed_text', speed_text),
            ('label', label),
            ('lag_text', P.lag_note(grp)),
            ('links', links),
            ('observed_in', sorted({d for e in grp for d in e.get('observed_in', [])})),
            ('last_seen', max((e.get('last_seen') or '' for e in grp), default='')),
        ]))

    # ---- clusters e grupos de endpoints -----------------------------------
    by_peer = OrderedDict()
    for g in groups:
        by_peer.setdefault(g['peer'], []).append(g)

    clusters, out_groups = [], []
    for peer, gs in by_peer.items():
        peer_short = P.short_dev(peer)
        ports = sum(g['ports'] for g in gs)
        dual = sum(1 for g in gs if g['dual'])
        single = len(gs) - dual
        subtypes = Counter(g['subtype'] for g in gs)
        is_srv = all(g['subtype'] == 'nic' for g in gs)
        short = 'SRV' if is_srv else 'EP'
        cid = 'CLUSTER:' + peer_short
        if is_srv:
            lines = ['%d portas NIC em %d grupos' % (ports, len(gs)),
                     '%d dual-port + %d NICs avulsas' % (dual, single),
                     'ligado ao %s' % peer_short]
            edge_sub = 'agrupamento heurístico por MAC'
            desc = _nic_desc_summary(topo, peer)
        else:
            parts = []
            for k in ('alom', 'dcbx', 'emulex', 'ap', 'nic'):
                if subtypes.get(k):
                    port_k = sum(g['ports'] for g in gs if g['subtype'] == k)
                    parts.append('%d %s%s' % (subtypes[k], SUBTYPE_LABEL[k],
                                              (' (%d portas)' % port_k) if port_k > subtypes[k] else ''))
            lines = ['%d portas em %d grupos' % (ports, len(gs)),
                     ' · '.join(parts),
                     'ligado ao %s' % peer_short]
            edge_sub = 'iLO/ALOM · DCBX · Emulex · AP'
            desc = ' · '.join(parts)
        clusters.append(OrderedDict([
            ('id', cid), ('peer', peer), ('peer_short', peer_short),
            ('short', short), ('is_srv', is_srv),
            ('ports', ports), ('groups', len(gs)), ('dual', dual), ('single', single),
            ('lines', lines), ('edge_label', '%d portas · %d grupos' % (ports, len(gs))),
            ('edge_sub', edge_sub), ('desc', desc),
            ('last_seen', max([devs[m].get('last_seen') or '' for g in gs for m in g['members']]
                              + [devs.get(peer, {}).get('last_seen') or ''])),
        ]))

    cid_by_peer = {c['peer']: c['id'] for c in clusters}
    for g in groups:
        g_last_seen = max([devs[m].get('last_seen') or '' for m in g['members']] or [''])
        g_peer_last_seen = devs.get(g['peer'], {}).get('last_seen') or ''
        out_groups.append(OrderedDict([
            ('id', g['id']),
            ('peer', g['peer']),
            ('peer_short', P.short_dev(g['peer'])),
            ('cluster', cid_by_peer[g['peer']]),
            ('subtype', g['subtype']),
            ('subtype_label', SUBTYPE_LABEL.get(g['subtype'], g['subtype'])),
            ('model', g['model']),
            ('vendor', g['vendor']),
            ('dual', g['dual']),
            ('ports', g['ports']),
            ('macs', g['macs']),
            ('ips', g['mgmt_ips']),
            ('last_seen', max(g_last_seen, g_peer_last_seen)),
            ('uplinks', [OrderedDict([
                ('peer', u['peer']), ('peer_short', P.short_dev(u['peer'])),
                ('peer_port', u['peer_port']), ('nic_port', u['nic_port']), ('mac', u['mac']),
            ]) for u in g['uplinks']]),
        ]))

    # ---- metadados ---------------------------------------------------------
    st = P.key_stats(topo)
    st['pairs'] = len(pair_edges)
    st['confirmed_pairs'] = sum(1 for e in pair_edges if e['confirmed'])
    st['endpoint_groups'] = len(groups)
    st['subif_pairs'] = sum(1 for e in pair_edges if e['subif'])
    confirmed_list = ['%s ↔ %s' % (P.short_dev(e['a']), P.short_dev(e['b']))
                      for e in pair_edges if e['confirmed']]
    meta = OrderedDict([
        ('title', 'Mapa L2 — JVE'),
        ('subtitle', 'Mapa interativo da rede — LLDP'),
        ('source', topo.get('source', '')),
        ('collected_at', topo.get('collected_at', '')),
        ('inputs', [OrderedDict([('device', i['device']), ('short', P.short_dev(i['device'])),
                                 ('format', i['format']), ('records', i['records']),
                                 ('collected_at', i.get('collected_at', ''))])
                    for i in topo['inputs']]),
        ('counts', st),
        ('confirmed_list', confirmed_list),
        ('generated_at', datetime.now().strftime('%Y-%m-%d %H:%M')),
        ('files', {'png': 'map_all.png', 'svg': 'map_all.svg'}),
    ])
    return OrderedDict([
        ('meta', meta), ('nodes', nodes), ('edges', pair_edges),
        ('clusters', clusters), ('groups', out_groups),
    ])


def render_html(model):
    tpl = (WEB_DIR / 'template.html').read_text(encoding='utf-8')
    css = (WEB_DIR / 'app.css').read_text(encoding='utf-8')
    parts = ['app_01_core.js', 'app_02_render.js', 'app_03_panel.js', 'app_04_ui.js']
    js = '\n'.join((WEB_DIR / f).read_text(encoding='utf-8') for f in parts)
    js = "(function () {\n'use strict';\n" + js + "\n})();"
    data = json.dumps(model, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    html = tpl.replace('{{CSS}}', css).replace('{{DATA}}', data).replace('{{JS}}', js)
    return html


def write_web(topo, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_html(build_model(topo)), encoding='utf-8')


def main(argv=None):
    ap = argparse.ArgumentParser(description='Gera interface interativa (HTML unico) a partir de topology.json')
    ap.add_argument('topology', nargs='?', default='out/topology.json')
    ap.add_argument('--out', default='out/index.html')
    args = ap.parse_args(argv)
    topo = json.loads(Path(args.topology).read_text(encoding='utf-8'))
    write_web(topo, args.out)
    print('Gerado %s (%d bytes)' % (args.out, Path(args.out).stat().st_size))
    return 0


if __name__ == '__main__':
    sys.exit(main())
