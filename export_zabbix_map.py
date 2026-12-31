#!/usr/bin/env python3
"""
export_zabbix_map.py - exporta um mapa Zabbix 7.0 (YAML) a partir de out/topology.json.

Nao usa API do Zabbix e nao altera `out/topology.json` nem o mapa `DC-JVE`.
O YAML gerado e um mapa NOVO (nome padrao: "Mapa L2 LLDP JVE") com elementos
tipo 4 (imagem + label), pronto para importacao manual no Zabbix 7.0.32.

Uso:
    python3 export_zabbix_map.py
    python3 export_zabbix_map.py --out out/zbx_map_lldp_core.yaml
    python3 export_zabbix_map.py --include-all --size 8000x6000
"""
import argparse
import base64
import json
import re
import sys
from collections import OrderedDict
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import build_web as B  # noqa: E402
import parse_lldp as P  # noqa: E402

ICON_NAME = 'Switch_48'
ICON_ASSET = HERE / 'assets' / 'zbx_switch_48.png'
DEFAULT_MAP_NAME = 'Mapa L2 LLDP JVE'
DEFAULT_OUT = HERE / 'out' / 'zbx_map_lldp_core.yaml'
DEFAULT_TOPOLOGY = HERE / 'out' / 'topology.json'
DEFAULT_TEMPLATE = HERE / 'zbx_export_sysmaps.yaml'
DEFAULT_SIZE = (4000, 2400)
EXPANDED_SIZE = (8000, 6000)
ELEMENT_W = 200
ELEMENT_H = 200
GRID_STEP = 240
GRID_COLS = 14
GRID_X = 120

# Tabela curada de web/app_01_core.js fabricPositions(), com escala para
# caixas de 200x200 px sem sobreposicao.
LAYOUT_SCALE = 1.65
BASE_LAYOUT = {
    'T28-DM4100': (500, 75), 'EDGE01-A': (700, 75), 'EDGE02-B': (900, 75),
    'FGT200F-MASTER': (1120, 75), 'FGT200F-SLAVE': (1320, 75),
    'M13': (430, 230), 'PE01': (870, 230),
    'Q13': (120, 400), 'F13': (290, 400), 'SW5520': (460, 400),
    'Q9': (630, 400), 'T28': (820, 400), 'T25': (990, 400), 'P01': (1160, 400),
    'Q12': (120, 525), 'SW-FARM': (290, 525), 'FortiGate-100F': (460, 525),
    'sw01.jve.w8telecom': (630, 525), 'SWAG-JVE45': (800, 525),
    'FW-FORTIGATE-VPN': (970, 525), 'sw-core-jve_dc-avato': (1140, 525),
    'Q02-01': (1310, 525), 'Q02-02': (1480, 525),
    'ARUBA-STK-DC': (190, 650), 'AVT-DC-BECOMEX-JVE': (520, 650),
    'T28-A2': (820, 650), 'T25-B2': (990, 650), 'T25-DM4100': (1160, 650),
    'J02': (1330, 650), 'FORTIGATE_A': (1500, 650), 'FORTIGATE_B': (1670, 650),
    'J11': (820, 780), 'CTSVS0003M': (990, 780),
}

DRAW_COLOR_CONFIRMED = '2E7D32'
DRAW_COLOR_ONE_SIDED = '00FFFF'


def snap(v):
    """Arredonda para o grid de 20 px do Zabbix."""
    return int(round(float(v) / 20.0)) * 20


def _clean(text, limit=None):
    s = re.sub(r'\s+', ' ', str(text or '')).strip()
    if limit and len(s) > limit:
        s = s[:limit - 1].rstrip() + '…'
    return s


def _plural(n, singular, plural):
    return '%d %s' % (n, singular if n == 1 else plural)


def _is_stale(last_seen):
    return not str(last_seen or '').strip()


def _node_label(short, extra, last_seen):
    lines = [_clean(short)]
    if extra:
        lines.append(_clean(extra, 28))
    if _is_stale(last_seen):
        lines.append('(?)')
    return '\n'.join(lines)


def _cluster_label(c):
    lines = [
        _clean('%s (%s)' % (c['short'], c['peer_short'])),
        '%s · %s' % (_plural(c['groups'], 'grupo', 'grupos'),
                     _plural(c['ports'], 'porta', 'portas')),
    ]
    if _is_stale(c.get('last_seen')):
        lines.append('(?)')
    return '\n'.join(lines)


def _choose_icon(node=None, is_cluster=False, is_edd_cluster=False, is_nic=False):
    """v1 usa exclusivamente o icone existente 'Switch_48' no Zabbix."""
    return ICON_NAME


def _nic_model_node(topo, sid):
    d = topo['devices'][sid]
    return {
        'id': sid,
        'short': P.short_dev(sid),
        'name': d.get('name') or sid,
        'type': 'device',
        'layer': 'endpoint',
        'kind': 'nic',
        'vendor': d.get('vendor') or '',
        'model': d.get('model') or '',
        'role': 'Endpoint NIC',
        'edd': False,
        'last_seen': d.get('last_seen') or '',
    }


def _raw_speed_text(grp):
    speeds = []
    for e in grp:
        sp = (e.get('speed') or '').strip()
        if sp and sp not in speeds:
            speeds.append(sp)
    if not speeds:
        n = len(grp)
        return _plural(n, 'enlace', 'enlaces')
    if len(speeds) == 1:
        return ('%d×%s' % (len(grp), speeds[0])) if len(grp) > 1 else speeds[0]
    return _plural(len(grp), 'enlace', 'enlaces')


def _aggregate_raw_edges(raw_edges, node_ids, include_kinds):
    groups = OrderedDict()
    for e in raw_edges:
        if e.get('kind') not in include_kinds:
            continue
        a, b = e.get('a'), e.get('b')
        if not a or not b or a == b or a not in node_ids or b not in node_ids:
            continue
        key = tuple(sorted((a, b)))
        groups.setdefault(key, []).append(e)

    out = []
    for key in sorted(groups):
        grp = groups[key]
        out.append({
            'a': key[0],
            'b': key[1],
            'confirmed': all(bool(e.get('confirmed')) for e in grp),
            'last_seen': max((e.get('last_seen') or '' for e in grp), default=''),
            'n': len(grp),
            'speed_text': _raw_speed_text(grp),
            'kinds': sorted({e.get('kind') for e in grp}),
        })
    return out


def _aggregate_model_edges(model, element_ids, edd_ids, edd_key):
    groups = OrderedDict()
    for e in model['edges']:
        ka = edd_key if e['a'] in edd_ids else e['a']
        kb = edd_key if e['b'] in edd_ids else e['b']
        if ka == kb or ka not in element_ids or kb not in element_ids:
            continue
        key = tuple(sorted((ka, kb)))
        groups.setdefault(key, []).append(e)

    out = []
    for key in sorted(groups):
        grp = groups[key]
        speeds = []
        for part in grp:
            st = part.get('speed_text') or ''
            if st and st not in speeds:
                speeds.append(st)
        out.append({
            'a': key[0],
            'b': key[1],
            'confirmed': all(bool(part.get('confirmed')) for part in grp),
            'last_seen': max((part.get('last_seen') or '' for part in grp), default=''),
            'n': sum(int(part.get('n') or 0) for part in grp) or len(grp),
            'speed_text': ' / '.join(speeds) if speeds else _plural(len(grp), 'enlace', 'enlaces'),
            'kinds': sorted({k for part in grp for k in (part.get('kinds') or [])}),
        })
    return out


def _link_label(link, link_ports):
    if not link_ports:
        return ''
    bits = []
    if link.get('speed_text'):
        bits.append(link['speed_text'])
    if 'nic' in (link.get('kinds') or []):
        bits.append('NIC')
    return ' · '.join(bits)


def _make_doc(template_doc, map_name, width, height, selements, links):
    ex = template_doc['zabbix_export']
    tmpl_map = ex['maps'][0]

    try:
        icon_raw = ICON_ASSET.read_bytes()
    except OSError as exc:
        raise ValueError('asset de icone ausente: %s' % ICON_ASSET) from exc
    images = [OrderedDict([
        ('name', ICON_NAME),
        ('imagetype', '1'),
        ('encodedImage', base64.b64encode(icon_raw).decode('ascii')),
    ])]

    new_map = OrderedDict()
    for k, v in tmpl_map.items():
        if k == 'name':
            new_map[k] = map_name
        elif k == 'width':
            new_map[k] = str(width)
        elif k == 'height':
            new_map[k] = str(height)
        elif k == 'selements':
            new_map[k] = selements
        elif k == 'shapes':
            new_map[k] = {}
        elif k == 'lines':
            new_map[k] = {}
        elif k == 'links':
            new_map[k] = links
        else:
            # Copia integralmente os defaults do template 7.0.
            new_map[k] = v

    return OrderedDict([
        ('zabbix_export', OrderedDict([
            ('version', ex.get('version', '7.0')),
            ('images', images),
            ('maps', [new_map]),
        ])),
    ])


def _to_plain(obj):
    """Converte OrderedDict/listas para dict/list Python puro (PyYAML safe_dump)."""
    if isinstance(obj, dict):
        return {k: _to_plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_to_plain(v) for v in obj]
    return obj


def _layout_elements(elements, width, height):
    """Posicoes deterministicas: tabela curada + externos + clusters + grade."""
    positions = {}
    clusters = []
    extras = []
    externals = []

    for key, el in elements.items():
        if el['kind'] == 'cluster':
            clusters.append(key)
        elif el.get('type') == 'external':
            externals.append(key)
        elif el.get('short') in BASE_LAYOUT:
            bx, by = BASE_LAYOUT[el['short']]
            positions[key] = (snap(bx * LAYOUT_SCALE), snap(by * LAYOUT_SCALE))
        else:
            extras.append(key)

    # Externos: duas colunas a direita da rede principal (6 nos na amostra).
    for idx, key in enumerate(sorted(externals)):
        positions[key] = (3060 + (idx % 2) * GRID_STEP, 160 + (idx // 2) * GRID_STEP)

    placed_y = [p[1] for p in positions.values()]
    main_max_y = max(placed_y) if placed_y else 0
    cluster_y = snap(main_max_y + 260)

    # Endpoint clusters primeiro (ordenados por id); EDD por ultimo.
    clusters.sort(key=lambda k: (k == 'CLUSTER:EDD', k))
    for idx, key in enumerate(clusters):
        positions[key] = (160 + idx * 300, cluster_y)

    grid_y = cluster_y + 260 if clusters else snap(main_max_y + 260)
    for idx, key in enumerate(sorted(extras)):
        col, row = idx % GRID_COLS, idx // GRID_COLS
        positions[key] = (GRID_X + col * GRID_STEP, grid_y + row * GRID_STEP)

    # Valida limites e sobreposicao antes de gerar o YAML.
    for key, (x, y) in positions.items():
        if x < 0 or y < 0 or x + ELEMENT_W > width or y + ELEMENT_H > height:
            raise ValueError(
                'elemento %s em (%d,%d) excede o mapa %dx%d; use --size maior (ex.: 8000x6000)'
                % (key, x, y, width, height))
    keys = sorted(positions)
    for i, a in enumerate(keys):
        ax, ay = positions[a]
        for b in keys[i + 1:]:
            bx, by = positions[b]
            if abs(ax - bx) < ELEMENT_W and abs(ay - by) < ELEMENT_H:
                raise ValueError('sobreposicao entre %s e %s em (%d,%d)/(%d,%d)'
                                 % (a, b, ax, ay, bx, by))
    return positions


def build_export(topo, template_doc, map_name=DEFAULT_MAP_NAME,
                 confirmed_only=False, exclude_stale=False,
                 hide_one_sided=False, include_nic=False, include_all=False,
                 link_ports=False, size=None):
    """Constroi o documento Zabbix 7.0. Retorna (doc, stats)."""
    model = B.build_model(topo)
    all_nodes = model['nodes']  # nao inclui NICs
    edd_nodes = [n for n in all_nodes if n['edd']]
    base_nodes = [n for n in all_nodes if not n['edd']]
    edd_ids = {n['id'] for n in edd_nodes}

    if size is None:
        width, height = EXPANDED_SIZE if (include_nic or include_all) else DEFAULT_SIZE
    else:
        width, height = size

    elements = OrderedDict()

    def add_node(n, is_nic=False, edd_member=False):
        key = n['id']
        last_seen = n.get('last_seen') or ''
        extra = n.get('model') or n.get('role') or n.get('kind') or ''
        elements[key] = {
            'id': key,
            'short': n.get('short') or key,
            'type': n.get('type') or 'device',
            'kind': 'node',
            'label': _node_label(n.get('short') or key, extra, last_seen),
            'last_seen': last_seen,
            'icon': _choose_icon(n, is_nic=is_nic),
            'is_nic': bool(is_nic),
            'edd_member': bool(edd_member),
        }

    if include_all:
        for n in all_nodes:
            add_node(n, edd_member=n['edd'])
        for sid in sorted(sid for sid, d in topo['devices'].items() if d.get('is_nic')):
            add_node(_nic_model_node(topo, sid), is_nic=True)
    else:
        for n in base_nodes:
            add_node(n)
        if edd_nodes:
            edd_last = max((n.get('last_seen') or '' for n in edd_nodes), default='')
            label = 'EDD\n%s' % _plural(len(edd_nodes), 'equipamento', 'equipamentos')
            if _is_stale(edd_last):
                label += '\n(?)'
            elements['CLUSTER:EDD'] = {
                'id': 'CLUSTER:EDD',
                'short': 'EDD',
                'type': 'device',
                'kind': 'cluster',
                'label': label,
                'last_seen': edd_last,
                'icon': _choose_icon({}, is_cluster=True, is_edd_cluster=True),
                'edd_member': False,
            }
        if include_nic:
            for sid in sorted(sid for sid, d in topo['devices'].items() if d.get('is_nic')):
                add_node(_nic_model_node(topo, sid), is_nic=True)
        else:
            for c in sorted(model['clusters'], key=lambda c: c['id']):
                elements[c['id']] = {
                    'id': c['id'],
                    'short': c['short'],
                    'type': 'device',
                    'kind': 'cluster',
                    'peer': c['peer'],
                    'label': _cluster_label(c),
                    'last_seen': c.get('last_seen') or '',
                    'icon': _choose_icon({}, is_cluster=True),
                    'edd_member': False,
                }

    # ---- links candidatos -------------------------------------------------
    links = []
    if include_all:
        links = _aggregate_raw_edges(
            topo.get('edges', []), set(elements), {'infra', 'firewall', 'nic'})
    else:
        edd_key = 'CLUSTER:EDD'
        if edd_nodes:
            links.extend(_aggregate_model_edges(model, set(elements), edd_ids, edd_key))
        else:
            links.extend(_aggregate_model_edges(model, set(elements), set(), edd_key))
        if include_nic:
            links.extend(_aggregate_raw_edges(topo.get('edges', []), set(elements), {'nic'}))
        else:
            for key, el in elements.items():
                if el.get('kind') != 'cluster' or key == 'CLUSTER:EDD':
                    continue
                peer = el.get('peer')
                if peer and peer in elements:
                    c = next((x for x in model['clusters'] if x['id'] == key), None)
                    links.append({
                        'a': key,
                        'b': peer,
                        'confirmed': False,
                        'last_seen': el.get('last_seen') or '',
                        'n': 1,
                        'speed_text': (c.get('edge_label') if c else ''),
                        'kinds': ['endpoint'],
                    })

    # ---- filtros ----------------------------------------------------------
    if exclude_stale:
        for key in [k for k, el in elements.items() if _is_stale(el.get('last_seen'))]:
            elements.pop(key, None)
        links = [l for l in links
                 if l['a'] in elements and l['b'] in elements
                 and not _is_stale(l.get('last_seen'))]

    if hide_one_sided or confirmed_only:
        links = [l for l in links if l.get('confirmed')]

    if confirmed_only:
        used = {x for l in links for x in (l['a'], l['b'])}
        for key in [k for k in elements if k not in used]:
            elements.pop(key, None)

    if not elements:
        raise ValueError('nenhum elemento restou apos os filtros')

    positions = _layout_elements(elements, width, height)

    # ---- selementids e selements -----------------------------------------
    keys = sorted(elements)
    ids = {}
    selements = []
    for idx, key in enumerate(keys, 1):
        sid = str(1000000 + idx)
        ids[key] = sid
        el = elements[key]
        x, y = positions[key]
        selements.append(OrderedDict([
            ('elementtype', '4'),
            ('label', el['label']),
            ('label_location', '1'),
            ('x', str(x)),
            ('y', str(y)),
            ('elementsubtype', '0'),
            ('areatype', '0'),
            ('width', str(ELEMENT_W)),
            ('height', str(ELEMENT_H)),
            ('viewtype', '0'),
            ('use_iconmap', '0'),
            ('selementid', sid),
            ('icon_off', {'name': ICON_NAME}),
            ('icon_on', {}),
            ('icon_disabled', {}),
            ('icon_maintenance', {}),
            ('urls', {}),
            ('evaltype', '0'),
        ]))

    out_links = []
    seen_pairs = set()
    for l in sorted(links, key=lambda x: (x['a'], x['b'])):
        a, b = l['a'], l['b']
        if a not in ids or b not in ids or a == b:
            continue
        pair = tuple(sorted((a, b)))
        if pair in seen_pairs:
            continue
        seen_pairs.add(pair)
        color = DRAW_COLOR_CONFIRMED if l.get('confirmed') else DRAW_COLOR_ONE_SIDED
        out_links.append(OrderedDict([
            ('drawtype', '2'),
            ('color', color),
            ('label', _link_label(l, link_ports)),
            ('selementid1', ids[pair[0]]),
            ('selementid2', ids[pair[1]]),
            ('linktriggers', {}),
        ]))

    doc = _to_plain(_make_doc(template_doc, map_name, width, height, selements, out_links))
    stats = validate_export(doc)
    stats.update({
        'map_name': map_name,
        'width': width,
        'height': height,
        'elements': len(selements),
        'links': len(out_links),
        'confirmed_links': sum(1 for l in out_links if l['color'] == DRAW_COLOR_CONFIRMED),
        'one_sided_links': sum(1 for l in out_links if l['color'] == DRAW_COLOR_ONE_SIDED),
    })
    return doc, stats


def validate_export(doc):
    """Valida o documento Zabbix 7.0 gerado. Levanta ValueError se invalido."""
    if not isinstance(doc, dict) or 'zabbix_export' not in doc:
        raise ValueError('YAML sem chave zabbix_export')
    ex = doc['zabbix_export']
    if str(ex.get('version')) != '7.0':
        raise ValueError('version deve ser 7.0')
    maps = ex.get('maps') or []
    if len(maps) != 1:
        raise ValueError('deve haver exatamente um mapa')
    m = maps[0]
    if not m.get('name') or m.get('name') == 'DC-JVE':
        raise ValueError('mapa deve ter nome novo, diferente de DC-JVE')
    if not isinstance(m.get('shapes'), dict) or not isinstance(m.get('lines'), dict):
        raise ValueError('shapes e lines devem ser objetos vazios')
    width, height = int(m.get('width')), int(m.get('height'))
    if width <= 0 or height <= 0:
        raise ValueError('width/height invalidos')

    images = ex.get('images') or []
    image_names = []
    for im in images:
        name = im.get('name')
        if name != ICON_NAME:
            raise ValueError('v1 deve usar apenas a imagem %s: %r' % (ICON_NAME, name))
        if name in image_names:
            raise ValueError('imagem duplicada: %s' % name)
        raw = base64.b64decode(im.get('encodedImage', ''), validate=True)
        if not raw.startswith(b'\x89PNG\r\n\x1a\n'):
            raise ValueError('imagem nao e PNG valido: %s' % name)
        image_names.append(name)
    if image_names != [ICON_NAME]:
        raise ValueError('images deve conter exatamente %s' % ICON_NAME)
    image_set = set(image_names)

    selements = m.get('selements') or []
    if not selements:
        raise ValueError('mapa sem selements')
    ids = {}
    boxes = []
    for s in selements:
        if str(s.get('elementtype')) != '4':
            raise ValueError('v1 deve usar apenas elemento tipo 4')
        sid = str(s.get('selementid'))
        if sid in ids:
            raise ValueError('selementid duplicado: %s' % sid)
        ids[sid] = s
        label = str(s.get('label') or '')
        if '{HOSTNAME}' in label or '{IPADDRESS}' in label:
            raise ValueError('label de elemento tipo 4 nao deve usar macro de host')
        icon = (s.get('icon_off') or {}).get('name')
        if icon != ICON_NAME or icon not in image_set:
            raise ValueError('todos os elementos devem usar o icone %s: %r' % (ICON_NAME, icon))
        x, y = int(s['x']), int(s['y'])
        if x % 20 or y % 20:
            raise ValueError('coordenada fora do grid de 20 px: %s (%d,%d)' % (sid, x, y))
        w, h = int(s.get('width', ELEMENT_W)), int(s.get('height', ELEMENT_H))
        if x < 0 or y < 0 or x + w > width or y + h > height:
            raise ValueError('elemento fora do mapa: %s (%d,%d)' % (sid, x, y))
        boxes.append((sid, x, y, w, h))
    for i, (ida, ax, ay, aw, ah) in enumerate(boxes):
        for idb, bx, by, bw, bh in boxes[i + 1:]:
            if abs(ax - bx) < min(aw, bw) and abs(ay - by) < min(ah, bh):
                raise ValueError('sobreposicao entre %s e %s' % (ida, idb))
    for i, (ida, ax, ay, aw, ah) in enumerate(boxes):
        for idb, bx, by, bw, bh in boxes[i + 1:]:
            dx, dy = ax - bx, ay - by
            if (dx * dx + dy * dy) ** 0.5 < 160:
                raise ValueError('elementos muito proximos (<160px): %s e %s' % (ida, idb))

    links = m.get('links') or []
    seen_pairs = set()
    for l in links:
        a, b = str(l.get('selementid1')), str(l.get('selementid2'))
        if a not in ids or b not in ids:
            raise ValueError('link com selementid inexistente: %s <-> %s' % (a, b))
        if a == b:
            raise ValueError('link consigo mesmo: %s' % a)
        if str(l.get('drawtype')) != '2':
            raise ValueError('drawtype deve ser 2')
        if l.get('color') not in (DRAW_COLOR_CONFIRMED, DRAW_COLOR_ONE_SIDED):
            raise ValueError('cor de link invalida: %r' % (l.get('color'),))
        pair = tuple(sorted((a, b)))
        if pair in seen_pairs:
            raise ValueError('link duplicado: %s <-> %s' % pair)
        seen_pairs.add(pair)

    stale = sum(1 for s in selements if '(?)' in str(s.get('label') or ''))
    return {
        'images': len(images),
        'stale_markers': stale,
        'confirmed_links': sum(1 for l in links if l.get('color') == DRAW_COLOR_CONFIRMED),
        'one_sided_links': sum(1 for l in links if l.get('color') == DRAW_COLOR_ONE_SIDED),
    }


def parse_size(text):
    if not text:
        return None
    m = re.match(r'^\s*(\d+)\s*[xX]\s*(\d+)\s*$', str(text))
    if not m:
        raise ValueError('--size deve ser LARGURAxALTURA, ex.: 4000x2400')
    w, h = int(m.group(1)), int(m.group(2))
    if w < ELEMENT_W or h < ELEMENT_H:
        raise ValueError('--size pequeno demais')
    return (w, h)


def build_arg_parser():
    p = argparse.ArgumentParser(
        description='Exporta mapa Zabbix 7.0 (YAML, elementos tipo 4) a partir de out/topology.json')
    p.add_argument('--topology', default=str(DEFAULT_TOPOLOGY),
                   help='topology.json de entrada (somente leitura)')
    p.add_argument('--template', default=str(DEFAULT_TEMPLATE),
                   help='zbx_export_sysmaps.yaml usado como referencia de schema/icones')
    p.add_argument('--out', default=str(DEFAULT_OUT),
                   help='arquivo YAML de saida (padrao: out/zbx_map_lldp_core.yaml)')
    p.add_argument('--map-name', default=DEFAULT_MAP_NAME,
                   help='nome do NOVO mapa (padrao: %s; nunca use DC-JVE)' % DEFAULT_MAP_NAME)
    p.add_argument('--size', default=None,
                   help='LARGURAxALTURA do mapa; padrao 4000x2400 (8000x6000 com --include-nic/--include-all)')
    p.add_argument('--confirmed-only', action='store_true',
                   help='somente links confirmados, removendo elementos isolados')
    p.add_argument('--exclude-stale', action='store_true',
                   help='exclui elementos e links com last_seen vazio')
    p.add_argument('--hide-one-sided', action='store_true',
                   help='oculta links nao confirmados (mantem os elementos)')
    p.add_argument('--include-nic', action='store_true',
                   help='expande NICs individuais no lugar dos clusters de endpoint')
    p.add_argument('--include-all', action='store_true',
                   help='expande todos os EDD e NICs individualmente (173 elementos)')
    p.add_argument('--link-ports', action='store_true',
                   help='inclui no label dos links o resumo de enlaces/velocidade')
    p.add_argument('--check-only', action='store_true',
                   help='valida um YAML existente (--out) sem gerar')
    p.add_argument('--quiet', action='store_true', help='nao imprime resumo')
    return p


def main(argv=None):
    args = build_arg_parser().parse_args(argv)
    out_path = Path(args.out)
    if args.check_only:
        try:
            doc = yaml.safe_load(out_path.read_text(encoding='utf-8'))
            stats = validate_export(doc)
        except Exception as exc:  # noqa: BLE001
            print('ERRO: %s' % exc, file=sys.stderr)
            return 1
        if not args.quiet:
            print('OK: %s — %d imagens, %d links, %d marcados (?).'
                  % (out_path, stats['images'], stats['confirmed_links'] + stats['one_sided_links'],
                     stats['stale_markers']))
        return 0

    topo_path = Path(args.topology)
    tmpl_path = Path(args.template)
    try:
        if out_path.resolve() == topo_path.resolve():
            raise ValueError('--out nao pode ser o topology.json (entrada somente leitura)')
        if out_path.resolve() == tmpl_path.resolve():
            raise ValueError('--out nao pode sobrescrever o template zbx_export_sysmaps.yaml')
        topo = json.loads(topo_path.read_text(encoding='utf-8'))
        template_doc = yaml.safe_load(tmpl_path.read_text(encoding='utf-8'))
        size = parse_size(args.size)
        doc, stats = build_export(
            topo, template_doc, map_name=args.map_name,
            confirmed_only=args.confirmed_only,
            exclude_stale=args.exclude_stale,
            hide_one_sided=args.hide_one_sided,
            include_nic=args.include_nic,
            include_all=args.include_all,
            link_ports=args.link_ports,
            size=size)
        text = yaml.safe_dump(doc, sort_keys=False, allow_unicode=True,
                              default_flow_style=False, width=120)
    except Exception as exc:  # noqa: BLE001
        print('ERRO: %s' % exc, file=sys.stderr)
        return 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(out_path.name + '.tmp')
    tmp.write_text(text, encoding='utf-8')
    tmp.replace(out_path)
    if not args.quiet:
        print('Gerado %s' % out_path)
        print('Mapa "%s" %dx%d — %d elementos, %d links (%d confirmados, %d um-lado), %d marcados (?).'
              % (stats['map_name'], stats['width'], stats['height'],
                 stats['elements'], stats['links'],
                 stats['confirmed_links'], stats['one_sided_links'], stats['stale_markers']))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
