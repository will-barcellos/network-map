#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
parse_lldp.py - parser de saidas LLDP (Huawei VRP / HPE Comware / DCN) -> topologia + mapa unico.

Uso:
    python3 parse_lldp.py raw_lldp.txt novos_lldp.txt [--outdir out] [--fresh]

Entradas suportadas (com prompt <HOST> antes de cada saida):
  * Huawei VRP:   <HOST>display lldp neighbor
                  ("<porta> has N neighbor(s):" + "Chave : valor")
  * HPE Comware:  <HOST>display lldp neighbor-information verbose
                  ("LLDP neighbor-information of port 29[Ten-GigabitEthernet1/0/29]:")
  * Comware detail, DCN detail (ver detectores em parse_all).

Comportamento padrao (merge nao destrutivo): se `--outdir/topology.json` ja existir,
os dados novos sao COMBINADOS com o existente (nunca sobrescrevem): dispositivos,
enlaces e entradas antigas que nao vieram nesta execucao sao preservados com o
seu `last_seen` anterior; o que veio nesta execucao recebe o timestamp atual.
Use `--fresh` para regerar do zero (descarta o topology.json existente).

Saidas em --outdir:
  topology.json, links.csv, devices.csv, REPORT.md
  map_all.dot/.svg/.png  -> mapa unico L2 (LLDP)
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import subprocess
import sys
from collections import Counter, OrderedDict
from datetime import datetime
from pathlib import Path

# --------------------------------------------------------------------------- #
# Regex e mapas de campos
# --------------------------------------------------------------------------- #
PROMPT_RE = re.compile(r'^<([^<>\s]+)>')
PROMPT_HASH_RE = re.compile(r'^([A-Za-z0-9][A-Za-z0-9_.\-]*)#')
HUAWEI_PORT_RE = re.compile(
    r'^([A-Za-z0-9][A-Za-z0-9/.\-]*)\s+has\s+(\d+)\s+neighbor\(s\):\s*$', re.I)
COMWARE_PORT_RE = re.compile(
    r'^LLDP neighbor-information of port\s+\d+\[([^\]]+)\]:')
COMWARE_DETAIL_PORT_RE = re.compile(r'^lldp neighbors\s+(.+?)\s*$', re.I)
COMWARE_DETAIL_FIELD_RE = re.compile(r'^\s+([a-z][a-z0-9\-]*)\s+(.*?)\s*$')
DCN_DETAIL_PORT_RE = re.compile(r'^(.+?)\s+list of\s+(\d+)\s+neighbor\(s\):\s*$', re.I)
DCN_DETAIL_FIELD_RE = re.compile(r'^    ([A-Za-z][A-Za-z0-9 /().\-]*?):\s?(.*)$')
KV_A_RE = re.compile(r'^([A-Za-z][A-Za-z0-9 ()/._\-]*?)\s*:\s?(.*)$')
KV_B_RE = re.compile(r'^\s+([A-Za-z][A-Za-z0-9 ()/._\-]*?)\s*:\s?(.*)$')
IPV4_RE = re.compile(r'^\d{1,3}(?:\.\d{1,3}){3}$')
IPV4_FIND_RE = re.compile(r'\b\d{1,3}(?:\.\d{1,3}){3}\b')
MAC_RE = re.compile(
    r'^(?:[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}|(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2})$')
SPEED_RE = re.compile(r'speed\s*\((\d+)\)', re.I)
PLACEHOLDERS = {'', '--', '-', 'not present', 'not supported', 'n/a', 'na', 'none'}


def is_mac(s) -> bool:
    return bool(MAC_RE.match((s or '').strip()))


def norm_mac(s) -> str:
    s = clean(s)
    if not is_mac(s):
        return s
    hx = re.sub(r'[^0-9a-fA-F]', '', s).lower()
    return '%s-%s-%s' % (hx[0:4], hx[4:8], hx[8:12])


def clean_opt(s) -> str:
    s = clean(s)
    return '' if s.lower() in PLACEHOLDERS else s

FIELD_MAP = {
    'chassisid': 'chassis_id',
    'portid': 'neighbor_port',
    'portidtype': 'neighbor_port_id_type',
    'portidsubtype': 'neighbor_port_id_type',
    'portdescription': 'neighbor_port_desc',
    'systemname': 'system_name',
    'systemdescription': 'system_description',
    'systemcapabilitiessupported': 'caps_supported',
    'systemcapabilitiesenabled': 'caps_enabled',
    'managementaddressvalue': 'mgmt_address',
    'managementaddress': 'mgmt_address',
    'opermau': 'oper_mau',
    'linkaggregationsupported': 'lag_supported',
    'linkaggregationenabled': 'lag_enabled',
    'aggregationportid': 'lag_port_id',
}


def norm_key(k: str) -> str:
    return re.sub(r'[^a-z0-9]', '', k.lower())


def clean(s) -> str:
    return re.sub(r'\s+', ' ', s or '').strip()


def canon_port(p: str) -> str:
    """Canonicaliza nome de porta p/ casar os dois lados (case/hifen/underscore)."""
    return re.sub(r'[^a-z0-9/]', '', (p or '').lower())


def short_port(p: str) -> str:
    low = (p or '').lower()
    for pre, abbr in (
        ('hundred-gigabit-ethernet', '100GE'),
        ('hundredgige', '100GE'),
        ('twenty-five-g-ethernet', '25GE'),
        ('twenty-five-gigabit-ethernet', '25GE'),
        ('forty-gigabit-ethernet', '40GE'),
        ('ten-gigabit-ethernet', '10GE'),
        ('ten-gigabitethernet', '10GE'),
        ('xgigabitethernet', 'XGE'),
        ('fortygige', '40GE'),
        ('gigabitethernet', 'GE'),
        ('ethernet ', 'Eth'),
    ):
        if low.startswith(pre):
            return abbr + (p or '')[len(pre):].lstrip('-')
    return p or ''


def parse_speed(oper_mau: str):
    m = SPEED_RE.search(oper_mau or '')
    return int(m.group(1)) if m else None


def speed_label(mbps) -> str:
    if not mbps:
        return ''
    if mbps % 1000 == 0:
        return '%dG' % (mbps // 1000)
    return '%dM' % mbps


def detect_vendor_model(sysname: str, sysdesc: str):
    """Retorna (vendor, model, kind) a partir do System name/description."""
    s = (sysname or '') + ' ' + (sysdesc or '')
    sl = s.lower()
    if any(x in sl for x in ('netxtreme', 'bcm57412', 'broadcom')):
        if 'm225p' in sl:
            model = 'Broadcom M225p'
        elif 'p225p' in sl:
            model = 'Broadcom P225p'
        elif 'bcm57412' in sl:
            model = 'Broadcom BCM57412' + (' OCP3' if 'ocp3' in sl else '')
        else:
            model = 'Broadcom NIC'
        return 'Broadcom', model, 'nic'
    if 'emulex' in sl or 'oneconnect' in sl:
        return 'Emulex', 'OneConnect 10Gb', 'nic'
    if 'proliant' in sl or 'embedded alom' in sl:
        m = re.search(r'(ProLiant\s+[A-Za-z0-9]+(?:\s+Gen\d+)?)', sysdesc or '', re.I)
        return 'HPE', (m.group(1) if m else 'ProLiant'), 'nic'
    if 'netengine' in sl:
        m = re.search(r'HUAWEI\s+(NetEngine[^,;]+)', sysdesc or '', re.I)
        model = clean(m.group(1)).strip(' .') if m else 'NetEngine'
        return 'Huawei', model, 'router'
    if 'mikrotik' in sl or 'routeros' in sl:
        m = re.search(r'\b(RB\d{3,4}[A-Za-z0-9+\-]*)', sysdesc or '')
        ver = re.search(r'RouterOS\s+([0-9.]+)', sysdesc or '')
        model = m.group(1) if m else 'RouterOS'
        if ver:
            model += ' (RouterOS %s)' % ver.group(1)
        return 'MikroTik', model, 'router'
    if 'uap-ac' in sl:
        m = re.search(r'(UAP-[A-Za-z0-9\-]+)', (sysdesc or '') + ' ' + (sysname or ''))
        return 'Ubiquiti', (m.group(1) if m else 'UAP'), 'ap'
    if 'dell' in sl or 'smartfabric' in sl or 'os10' in sl:
        m = re.search(r'System Type:\s*([A-Za-z0-9\-]+)', sysdesc or '') or \
            re.search(r'\b(S\d{4}[A-Za-z0-9\-]*)\b', sysdesc or '')
        return 'Dell', (m.group(1) if m else 'Dell'), 'switch'
    if 'huawei' in sl:
        if 'cloudengine' in sl:
            m = re.search(r'(?:HUAWEI\s+)?(CloudEngine\s+[A-Za-z0-9\-]+)', sysdesc or '', re.I)
            if m:
                return 'Huawei', clean(m.group(1)), 'switch'
        m = re.search(r'Huawei Switch\s+([A-Za-z0-9\-]+)', sysdesc or '')
        if m and m.group(1).lower() not in ('huawei', 'yunshan'):
            return 'Huawei', m.group(1), 'switch'
        m = re.search(r'\b(S\d{4}-[A-Za-z0-9\-]+)\b', sysdesc or '') or \
            re.search(r'\b(CE\d{4}[A-Za-z0-9\-]*)\b', sysdesc or '') or \
            re.search(r'\((S\d{4})\s+V', sysdesc or '')
        return 'Huawei', (m.group(1) if m else 'Huawei'), 'switch'
    if 'aruba' in sl:
        m = re.search(r'Aruba\s+([A-Za-z0-9]+)\s+([A-Za-z0-9\-]+)', sysdesc or '', re.I)
        model = ('%s %s' % (m.group(1), m.group(2))) if m else 'Aruba'
        return 'HPE', model, 'switch'
    if re.search(r'\b(hpe|hewlett|hp)\b', sl):
        m = re.search(r'HPE\s+(FF\s+[A-Za-z0-9\-+]+)', sysdesc or '')
        if m:
            return 'HPE', m.group(1), 'switch'
        m = re.search(r'HPE\s+(\d{4}-[A-Za-z0-9+\-]+\s+[A-Za-z0-9+\s]*?)\s+Switch', sysdesc or '')
        if m:
            return 'HPE', m.group(1).strip(), 'switch'
        m = re.search(r'HPE\s+(\d{4}\s+\d+G[^C]*?Swch\s+[A-Za-z0-9]+)', sysdesc or '')
        if m:
            return 'HPE', m.group(1).strip(), 'switch'
        m = re.search(r'HPE\s+(\d{4}\s+[A-Za-z0-9+\s]+?)\s+(?:Switch|Swch)', sysdesc or '')
        if m:
            return 'HPE', m.group(1).strip(), 'switch'
        m = re.search(r'HP\s+(A\d{4}-[A-Za-z0-9\-]+(?:\s+[A-Z]{2})?)\s+Switch', sysdesc or '')
        if m:
            return 'HPE', m.group(1).strip(), 'switch'
        return 'HPE', 'HPE', 'switch'
    if 'fortigate' in sl:
        m = re.search(r'FortiGate-([A-Za-z0-9]+)', sysname or '') or \
            re.search(r'FortiGate-([A-Za-z0-9]+)', sysdesc or '')
        return 'Fortinet', 'FortiGate-' + (m.group(1) if m else '?'), 'firewall'
    if 'datacom' in sl or 'dm4270' in sl or re.search(r'\b(dm\d{4}|dmswitch)\b', sl):
        m = (re.search(r'DATACOM,\s*(DM\d{3,4})', sysdesc or '', re.I) or
             re.search(r'\b(DM\d{3,4}[A-Za-z0-9\-]*)', sysdesc or '', re.I) or
             re.search(r'(DmSwitch\s+[A-Za-z0-9]+)', sysdesc or '', re.I))
        return 'Datacom', (clean(m.group(1)) if m else 'Datacom'), 'switch'
    return 'Unknown', 'Unknown', 'unknown'


# --------------------------------------------------------------------------- #
# Parsers
# --------------------------------------------------------------------------- #
def split_chunks(text: str):
    chunks, name, buf = [], None, []
    for line in text.splitlines():
        m = PROMPT_RE.match(line) or PROMPT_HASH_RE.match(line)
        if m:
            if name is not None:
                chunks.append((name, '\n'.join(buf)))
            name, buf = m.group(1), []
        elif name is not None:
            buf.append(line)
    if name is not None:
        chunks.append((name, '\n'.join(buf)))
    return chunks


def set_field(fields, target, val):
    """Grava campo; para Management address preserva o primeiro IPv4 (ha saidas com All802/IPv6 depois)."""
    if target == 'mgmt_address' and IPV4_RE.match(fields.get('mgmt_address', '')):
        return
    fields[target] = val


def finalize_record(local_dev, local_port, fields, fmt):
    sysname = clean_opt(fields.get('system_name'))
    sysdesc = clean_opt(fields.get('system_description'))
    portdesc = clean_opt(fields.get('neighbor_port_desc'))
    vendor, model, kind = detect_vendor_model(sysname, sysdesc)
    caps = clean_opt(fields.get('caps_supported', '') + ' ' + fields.get('caps_enabled', ''))
    caps_n = re.sub(r'[^a-z]', '', caps.lower())
    station_only = 'stationonly' in caps_n and not any(
        x in caps_n for x in ('bridge', 'router', 'wlanaccesspoint', 'repeater'))
    nport = clean_opt(fields.get('neighbor_port'))
    chassis = clean_opt(fields.get('chassis_id'))
    if is_mac(nport):
        nport = norm_mac(nport)
    if is_mac(chassis):
        chassis = norm_mac(chassis)
    pid_type = clean_opt(fields.get('neighbor_port_id_type')).lower()
    pid_kind = re.sub(r'[^a-z]', '', pid_type)
    is_alo = 'proliant' in sysdesc.lower() or 'embedded alom' in portdesc.lower()
    is_ap = kind == 'ap' or 'wlanaccesspoint' in caps_n
    anon_mac_nic = (not sysname and not sysdesc and not caps.strip() and
                    pid_kind == 'macaddress' and is_mac(chassis) and is_mac(nport))
    is_nic = bool(station_only or kind == 'nic' or is_alo or is_ap or anon_mac_nic)
    subtype = ''
    if is_ap:
        kind, subtype = 'ap', 'ap'
    elif is_alo:
        kind, subtype, vendor = 'nic', 'alom', 'HPE'
        if model == 'Unknown':
            model = 'ProLiant'
    elif is_nic:
        kind, subtype = 'nic', 'nic'
        if anon_mac_nic:
            subtype, vendor, model = 'dcbx', 'Unknown', 'Unknown'
            m = re.search(r'(ConnectX[-\s]?[0-9A-Za-z ]+)', portdesc, re.I)
            if m:
                vendor, model, subtype = 'Mellanox', clean(m.group(1)), 'nic'
        elif vendor == 'Emulex':
            subtype = 'emulex'
    mgmt_raw = clean_opt(fields.get('mgmt_address'))
    mip = IPV4_FIND_RE.search(mgmt_raw)
    mgmt_ip = mip.group(0) if mip else ''
    if is_nic:
        neighbor_key = 'NIC:' + (chassis or nport)
    else:
        neighbor_key = sysname or ('unknown:' + (chassis or nport))
    return OrderedDict([
        ('local_device', local_dev),
        ('local_port', local_port),
        ('neighbor_key', neighbor_key),
        ('neighbor_port', nport),
        ('neighbor_port_desc', portdesc),
        ('neighbor_port_id_type', clean_opt(fields.get('neighbor_port_id_type'))),
        ('chassis_id', chassis),
        ('system_name_raw', sysname),
        ('system_description_raw', sysdesc),
        ('vendor', vendor),
        ('model', model),
        ('kind', kind),
        ('subtype', subtype),
        ('is_nic', is_nic),
        ('caps', caps),
        ('mgmt_address_raw', mgmt_raw),
        ('mgmt_ip', mgmt_ip),
        ('oper_mau', clean(fields.get('oper_mau'))),
        ('speed_mbps', parse_speed(fields.get('oper_mau'))),
        ('lag_enabled', clean(fields.get('lag_enabled'))),
        ('lag_port_id', clean(fields.get('lag_port_id'))),
        ('format', fmt),
    ])


def parse_huawei_short(local_dev, text):
    """<HOST>display lldp neighbor (VRP, formato resumido)."""
    records, fields, last_key = [], {}, None
    local_port, in_block = None, False

    def flush():
        nonlocal fields, last_key
        if in_block and (fields.get('neighbor_port') or fields.get('system_name')):
            records.append(finalize_record(local_dev, local_port, fields, 'huawei-short'))
        fields, last_key = {}, None

    for raw in text.splitlines():
        s = raw.strip()
        if not s:
            continue
        m = HUAWEI_PORT_RE.match(s)
        if m:
            flush()
            local_port, in_block = m.group(1), True
            continue
        if not in_block:
            continue
        m = KV_A_RE.match(s)
        if m:
            key = norm_key(m.group(1))
            val = m.group(2).strip()
            if last_key == 'systemdescription' and (
                    key == 'systemdescription' or
                    key not in FIELD_MAP and key not in ('neighborindex', 'expiredtime', 'oid')):
                # continuacao do System description (ex.: "OS Version: ...", "System Type: ...")
                fields['system_description'] = fields.get('system_description', '') + ' ' + s
                continue
            last_key = key
            if key == 'neighborindex' and (fields.get('neighbor_port') or fields.get('system_name')):
                flush()
                continue
            target = FIELD_MAP.get(key)
            if target:
                set_field(fields, target, val)
        elif last_key == 'systemdescription':
            fields['system_description'] = fields.get('system_description', '') + ' ' + s
    flush()
    return records


def parse_comware_verbose(local_dev, text):
    """<HOST>display lldp neighbor-information verbose (Comware 7)."""
    records, fields, last_key = [], {}, None
    local_port, in_block = None, False

    def flush():
        nonlocal fields, last_key
        if in_block and (fields.get('neighbor_port') or fields.get('system_name')):
            records.append(finalize_record(local_dev, local_port, fields, 'comware-verbose'))
        fields, last_key = {}, None

    for raw in text.splitlines():
        s = raw.strip()
        if not s:
            continue
        m = COMWARE_PORT_RE.match(s)
        if m:
            flush()
            local_port, in_block = m.group(1), True
            continue
        if not in_block:
            continue
        if raw[:1] in (' ', '\t'):
            m = KV_B_RE.match(raw)
            if m:
                key = norm_key(m.group(1))
                val = m.group(2).strip()
                last_key = key
                target = FIELD_MAP.get(key)
                if target:
                    set_field(fields, target, val)
            elif last_key == 'systemdescription':
                fields['system_description'] = fields.get('system_description', '') + ' ' + s
    flush()
    return records


def _unquote_detail(v: str) -> str:
    v = (v or '').strip()
    if len(v) >= 2 and v[0] == '"' and v[-1] == '"':
        v = v[1:-1]
        v = (v.replace('\\r\\n', ' ').replace('\\n', ' ').replace('\\r', ' ')
              .replace('\\"', '"'))
    return v


def parse_comware_detail(local_dev, text):
    """<HOST># show lldp neighbors detail (Comware 7, formato 'lldp neighbors <porta>')."""
    records, fields = [], {}
    local_port, in_block = None, False

    def flush():
        nonlocal fields, in_block
        if in_block and (fields.get('neighbor_port') or fields.get('system_name')):
            records.append(finalize_record(local_dev, local_port, fields, 'comware-detail'))
        fields, in_block = {}, False

    for raw in text.splitlines():
        s = raw.strip()
        if not s:
            continue
        m = COMWARE_DETAIL_PORT_RE.match(s)
        if m:
            flush()
            local_port = m.group(1)
            continue
        if local_port is None:
            continue
        if re.match(r'^neighbor\s+\d+\s*$', s, re.I):
            flush()
            in_block = True
            continue
        if not in_block:
            continue
        m = COMWARE_DETAIL_FIELD_RE.match(raw)
        if not m:
            continue
        key = norm_key(m.group(1))
        target = FIELD_MAP.get(key)
        if target:
            set_field(fields, target, _unquote_detail(m.group(2)))
    flush()
    return records


def parse_dcn_detail(local_dev, text):
    """<HOST>#show lldp neighbor detail (formato 'Ethernet 1/x list of N neighbor(s):')."""
    records, fields, raw_fields = [], {}, {}
    local_port, in_block, last_key = None, False, None

    def apply_fields():
        nonlocal fields
        for key, val in raw_fields.items():
            val = clean(val)
            if key.startswith('chassisid'):
                fields['chassis_id'] = val
            elif key.startswith('portid'):
                fields['neighbor_port'] = clean(val.split('(', 1)[0]) if '(' in val else val
                fields['neighbor_port_id_type'] = 'mac address' if is_mac(fields['neighbor_port']) else 'interface name'
            elif key == 'portdescription':
                fields['neighbor_port_desc'] = val
            elif key == 'systemname':
                fields['system_name'] = val
            elif key == 'systemdescription':
                fields['system_description'] = val
            elif key == 'systemcapabilities':
                m = re.match(r'^(.*?)(?:\s*\(|$)', val)
                sup = (m.group(1) if m else val).strip()
                enabled = ','.join(x.strip().rstrip('*') for x in sup.split(',') if x.strip().endswith('*'))
                fields['caps_supported'] = sup.replace('*', '').strip()
                fields['caps_enabled'] = enabled
            elif key == 'managementaddress':
                m = IPV4_FIND_RE.search(val)
                if m:
                    fields['mgmt_address'] = m.group(0)
            elif key == 'linkaggregation':
                m = re.search(r'Aggregation Status:\s*(\w+)', val)
                if m:
                    fields['lag_enabled'] = 'Yes' if m.group(1).lower() == 'enabled' else 'No'
                m = re.search(r'Aggreg Port ID:\s*(\S+)', val)
                if m:
                    fields['lag_port_id'] = m.group(1)

    def flush():
        nonlocal fields, raw_fields, in_block, last_key
        if in_block:
            apply_fields()
            if fields.get('neighbor_port') or fields.get('system_name'):
                records.append(finalize_record(local_dev, local_port, fields, 'dcn-detail'))
        fields, raw_fields, in_block, last_key = {}, {}, False, None

    for raw in text.splitlines():
        s = raw.strip()
        if not s:
            continue
        m = DCN_DETAIL_PORT_RE.match(s)
        if m:
            flush()
            local_port = m.group(1).strip()
            continue
        if local_port is None:
            continue
        if s == 'Neighbor:':
            flush()
            in_block = True
            continue
        if not in_block:
            continue
        m = DCN_DETAIL_FIELD_RE.match(raw)
        if m:
            name = m.group(1).strip()
            val = m.group(2).strip()
            key = norm_key(name)
            last_key = key
            if key in raw_fields:
                raw_fields[key] += ' ' + val
            else:
                raw_fields[key] = val
            continue
        if last_key and raw.startswith(' '):
            raw_fields[last_key] = raw_fields.get(last_key, '') + ' ' + s
    flush()
    return records


def parse_all(text: str, allow_empty: bool = False):
    chunks, records = split_chunks(text), []
    info = OrderedDict()
    for local_dev, body in chunks:
        if not body.strip():
            continue  # prompt ecoado sem saida (ex.: "<HOST>" repetido)
        lines = [l.strip() for l in body.splitlines()]
        has_comware = any(COMWARE_PORT_RE.match(l) for l in lines)
        has_comware_detail = any(COMWARE_DETAIL_PORT_RE.match(l) for l in lines)
        has_dcn_detail = any(DCN_DETAIL_PORT_RE.match(l) for l in lines)
        has_huawei = any(HUAWEI_PORT_RE.match(l) for l in lines)
        if has_comware:
            recs, fmt = parse_comware_verbose(local_dev, body), 'comware-verbose'
        elif has_comware_detail:
            recs, fmt = parse_comware_detail(local_dev, body), 'comware-detail'
        elif has_dcn_detail:
            recs, fmt = parse_dcn_detail(local_dev, body), 'dcn-detail'
        elif has_huawei:
            recs, fmt = parse_huawei_short(local_dev, body), 'huawei-short'
        else:
            recs, fmt = [], 'unknown'
        if not recs:
            if not allow_empty:
                if fmt == 'unknown':
                    raise ValueError('formato LLDP nao reconhecido em <%s> (nada foi parseado)' % local_dev)
                raise ValueError('nenhum vizinho extraido de <%s> (formato=%s)' % (local_dev, fmt))
            print('[aviso] nenhum vizinho extraido de <%s> (formato=%s)' % (local_dev, fmt),
                  file=sys.stderr)
        if local_dev in info:
            cur = info[local_dev]
            cur['records'] += len(recs)
            fmts = cur['format'].split('+')
            if fmt not in fmts:
                cur['format'] = '+'.join(fmts + [fmt])
        else:
            info[local_dev] = {'device': local_dev, 'format': fmt, 'records': len(recs)}
        records.extend(recs)
    if not info and not allow_empty:
        raise ValueError('nenhum bloco LLDP reconhecido nas entradas (faltam prompts <HOST>?)')
    return list(info.values()), records


# --------------------------------------------------------------------------- #
# Montagem da topologia
# --------------------------------------------------------------------------- #
def build_topology(text: str, source_name: str = '', allow_empty: bool = False):
    chunk_info, records = parse_all(text, allow_empty=allow_empty)
    devices = OrderedDict()

    def get_dev(key):
        if key not in devices:
            devices[key] = OrderedDict([
                ('id', key), ('name', key), ('kind', 'unknown'), ('subtype', ''), ('vendor', ''),
                ('model', ''), ('mgmt_ips', []), ('chassis_ids', []), ('sysnames', []),
                ('caps', ''), ('sysdesc', ''), ('is_nic', key.startswith('NIC:')), ('mac', ''),
                ('seen_in_lldp', False), ('local_chunks', []), ('nic_port_desc', ''),
                ('last_seen', ''),
            ])
        return devices[key]

    for ch in chunk_info:
        lc = get_dev(ch['device'])['local_chunks']
        if ch['format'] not in lc:
            lc.append(ch['format'])

    for r in records:
        d = get_dev(r['neighbor_key'])
        d['seen_in_lldp'] = True
        if r['is_nic']:
            d['kind'] = r['kind']
            d['is_nic'] = True
            if r['subtype']:
                d['subtype'] = r['subtype']
        elif r['kind'] != 'unknown':
            d['kind'] = r['kind']
        if r['vendor'] and r['vendor'] != 'Unknown':
            d['vendor'] = r['vendor']
        if r['model'] and r['model'] != 'Unknown':
            d['model'] = r['model']
        if r['system_name_raw'] and r['system_name_raw'] not in d['sysnames']:
            d['sysnames'].append(r['system_name_raw'])
        if len(r['system_description_raw']) > len(d['sysdesc']):
            d['sysdesc'] = r['system_description_raw']
        if r['mgmt_ip'] and r['mgmt_ip'] not in d['mgmt_ips']:
            d['mgmt_ips'].append(r['mgmt_ip'])
        if r['chassis_id'] and r['chassis_id'] not in d['chassis_ids']:
            d['chassis_ids'].append(r['chassis_id'])
        if r['caps']:
            d['caps'] = r['caps']
        if r['is_nic'] and r['neighbor_port_desc'] and not d['nic_port_desc']:
            d['nic_port_desc'] = r['neighbor_port_desc']

    for d in devices.values():
        d['mgmt_ips'] = sorted(set(d['mgmt_ips']),
                               key=lambda ip: tuple(int(x) for x in ip.split('.')))
        if d['kind'] == 'ap' and d['subtype'] != 'ap':
            d['subtype'] = 'ap'
        if d['is_nic']:
            mac = ''
            for r in records:
                if r['neighbor_key'] != d['id'] or not r['is_nic']:
                    continue
                cand = r['chassis_id'] if is_mac(r['chassis_id']) else (
                    r['neighbor_port'] if is_mac(r['neighbor_port']) else '')
                if cand:
                    mac = cand
                    break
            d['mac'] = mac
            d['name'] = ('AP ' if d['subtype'] == 'ap' else 'NIC ') + (
                mac or (d['chassis_ids'][0] if d['chassis_ids'] else d['id'].split(':', 1)[-1]))

    # ---- aliases de porta: vizinho pode anunciar a porta local com outro nome
    # (ex.: DCN anuncia "Port25"/"eth-1/27" e a descricao traz "Ethernet 1/26")
    local_ports = {}
    for r in records:
        local_ports.setdefault(r['local_device'], {})[canon_port(r['local_port'])] = r['local_port']
    for r in records:
        target = local_ports.get(r['neighbor_key'])
        if not target or canon_port(r['neighbor_port']) in target:
            continue
        desc = r.get('neighbor_port_desc') or ''
        cd = canon_port(desc)
        if cd and cd in target:
            r['neighbor_port'] = target[cd]

    # ---- display de portas (nome local tem prioridade) ----
    display = {}
    for r in records:
        display.setdefault((r['local_device'], canon_port(r['local_port'])), r['local_port'])
        display.setdefault((r['neighbor_key'], canon_port(r['neighbor_port'])), r['neighbor_port'])
    for r in records:
        display[(r['local_device'], canon_port(r['local_port']))] = r['local_port']

    obs_set = set()
    for r in records:
        obs_set.add((r['local_device'], canon_port(r['local_port']),
                     r['neighbor_key'], canon_port(r['neighbor_port'])))

    raw_edges = OrderedDict()
    for r in records:
        ld, nd = r['local_device'], r['neighbor_key']
        lp = (ld, canon_port(r['local_port']))
        np_ = (nd, canon_port(r['neighbor_port']))
        if ld == nd:
            key = ('stack',) + tuple(sorted([lp, np_]))
        else:
            key = tuple(sorted([lp, np_]))
        e = raw_edges.get(key)
        if e is None:
            e = {'endpoints': [lp, np_], 'observations': [], 'speed_mbps': None,
                 'lag': OrderedDict(), 'stack': ld == nd, 'nic_desc': ''}
            raw_edges[key] = e
        e['observations'].append(r)
        if r['speed_mbps'] and not e['speed_mbps']:
            e['speed_mbps'] = r['speed_mbps']
        if r['lag_enabled'] or r['lag_port_id']:
            e['lag'][nd] = {'enabled': r['lag_enabled'], 'id': r['lag_port_id']}
        if r['is_nic'] and r['neighbor_port_desc'] and not e['nic_desc']:
            e['nic_desc'] = r['neighbor_port_desc']

    edges = []
    for i, e in enumerate(raw_edges.values(), 1):
        ep1, ep2 = e['endpoints']
        confirmed = False
        for r in e['observations']:
            rev = (r['neighbor_key'], canon_port(r['neighbor_port']),
                   r['local_device'], canon_port(r['local_port']))
            if rev in obs_set:
                confirmed = True
        d1, d2 = ep1[0], ep2[0]
        if e['stack']:
            kind = 'stack'
        elif devices[d1]['is_nic'] or devices[d2]['is_nic']:
            kind = 'nic'
        elif 'firewall' in (devices[d1]['kind'], devices[d2]['kind']):
            kind = 'firewall'
        else:
            kind = 'infra'
        a_port = display.get(ep1, ep1[1])
        b_port = display.get(ep2, ep2[1])
        edges.append(OrderedDict([
            ('id', i), ('kind', kind), ('confirmed', confirmed),
            ('status', 'bidirecional' if confirmed else 'um-lado'),
            ('a', d1), ('a_port', a_port), ('a_port_short', short_port(a_port)),
            ('b', d2), ('b_port', b_port), ('b_port_short', short_port(b_port)),
            ('speed_mbps', e['speed_mbps']), ('speed', speed_label(e['speed_mbps'])),
            ('lag', e['lag']),
            ('nic_desc', e['nic_desc']),
            ('observed_in', sorted({r['local_device'] for r in e['observations']})),
            ('last_seen', ''),
        ]))

    topo = OrderedDict([
        ('source', source_name), ('collected_at', ''), ('inputs', chunk_info),
        ('devices', devices), ('edges', edges),
    ])
    topo['servers_guess'] = build_servers(topo)
    return topo


# --------------------------------------------------------------------------- #
# Merge nao destrutivo (novos dados combinados com o topology.json existente)
# --------------------------------------------------------------------------- #
def edge_key(e):
    """Identidade canonica de um enlace: par (dispositivo, porta canonica)."""
    return tuple(sorted([
        (e['a'], canon_port(e['a_port'])),
        (e['b'], canon_port(e['b_port'])),
    ]))


def _merge_source(old_src, new_src):
    out = []
    for part in (old_src or '').split(' + ') + (new_src or '').split(' + '):
        part = part.strip()
        if part and part not in out:
            out.append(part)
    return ' + '.join(out)


def _merge_list(ov, fv):
    out = []
    for v in (ov or []) + (fv or []):
        if v not in out:
            out.append(v)
    return out


def _merge_device(old, fresh, stamp, local_collectors):
    m = OrderedDict()
    keys = [k for k in list(old.keys()) + [k for k in fresh.keys() if k not in old]
            if k != 'last_seen']
    for k in keys:
        ov, fv = old.get(k), fresh.get(k)
        if k == 'id':
            m[k] = ov or fv
        elif k in ('mgmt_ips', 'chassis_ids', 'sysnames'):
            vals = _merge_list(ov, fv)
            if k == 'mgmt_ips':
                def _ipkey(ip):
                    try:
                        return (0, tuple(int(x) for x in ip.split('.')))
                    except (ValueError, AttributeError):
                        return (1, (0,))
                vals = sorted(set(vals), key=_ipkey)
            m[k] = vals
        elif k == 'local_chunks':
            if old.get('id') in local_collectors:
                m[k] = list(fv or [])
            else:
                m[k] = _merge_list(ov, fv)
        elif k in ('seen_in_lldp', 'is_nic'):
            m[k] = bool(ov) or bool(fv)
        elif k == 'kind':
            m[k] = fv if fv not in (None, '', 'unknown') else (ov or fv)
        elif k in ('subtype', 'vendor', 'model', 'caps', 'sysdesc', 'mac', 'nic_port_desc', 'name'):
            m[k] = fv if fv not in (None, '', 'Unknown') else (ov if ov not in (None,) else fv)
        else:
            m[k] = fv if fv not in (None, '') else ov
    m['last_seen'] = stamp
    return m


def _merge_edge(old, fresh, stamp):
    m = OrderedDict()
    if old is None:
        m.update(fresh)
        m['last_seen'] = stamp
        return m
    keys = [k for k in list(old.keys()) + [k for k in fresh.keys() if k not in old]
            if k != 'last_seen']
    confirmed = bool(old.get('confirmed')) or bool(fresh.get('confirmed'))
    for k in keys:
        ov, fv = old.get(k), fresh.get(k)
        if k == 'id':
            m[k] = ov if ov is not None else fv
        elif k == 'confirmed':
            m[k] = confirmed
        elif k == 'status':
            m[k] = 'bidirecional' if confirmed else (fv or ov)
        elif k == 'observed_in':
            m[k] = sorted(set(_merge_list(ov, fv)))
        elif k == 'lag':
            d = OrderedDict(ov or {})
            d.update(fv or {})
            m[k] = d
        elif k == 'speed_mbps':
            m[k] = fv if fv else ov
        else:
            m[k] = fv if fv not in (None, '') else ov
    m['last_seen'] = stamp
    return m


def merge_topologies(old, fresh, stamp):
    """Combina `fresh` (coleta atual) sobre `old` (topology.json existente).

    - old=None: apenas carimba last_seen/collected_at em tudo que veio na coleta.
    - Dispositivos/enlaces/entradas ausentes na coleta atual sao preservados
      intactos (com o last_seen anterior); os presentes sao atualizados e
      recebem o timestamp `stamp`.
    - Garante que nenhum dispositivo/entrada/enlace existente seja removido.
    """
    if old is None:
        out = OrderedDict(fresh)
        out['collected_at'] = stamp
        inputs = []
        for i in fresh.get('inputs') or []:
            j = OrderedDict(i)
            j['collected_at'] = stamp
            inputs.append(j)
        out['inputs'] = inputs
        for d in out['devices'].values():
            d['last_seen'] = stamp
        for e in out['edges']:
            e['last_seen'] = stamp
        return out

    old_devs = old.get('devices') or {}
    fresh_devs = fresh.get('devices') or {}
    local_collectors = {i['device'] for i in fresh.get('inputs') or []}
    devices = OrderedDict()
    for did, d in old_devs.items():
        od = OrderedDict(d)
        od.setdefault('last_seen', '')
        devices[did] = od
    for did, fd in fresh_devs.items():
        if did in devices:
            devices[did] = _merge_device(devices[did], fd, stamp, local_collectors)
        else:
            nd = OrderedDict(fd)
            nd['last_seen'] = stamp
            devices[did] = nd

    old_edges = old.get('edges') or []
    fresh_edges = fresh.get('edges') or []
    merged_edges = OrderedDict()
    for e in old_edges:
        oe = OrderedDict(e)
        oe.setdefault('last_seen', '')
        merged_edges[edge_key(oe)] = oe
    next_id = max([e.get('id') or 0 for e in old_edges] + [0]) + 1
    for fe in fresh_edges:
        k = edge_key(fe)
        if k in merged_edges:
            merged_edges[k] = _merge_edge(merged_edges[k], fe, stamp)
        else:
            merged_edges[k] = _merge_edge(None, fe, stamp)
            merged_edges[k]['id'] = next_id
            next_id += 1
    edges = list(merged_edges.values())

    old_inputs = OrderedDict((i['device'], i) for i in old.get('inputs') or [])
    fresh_inputs = OrderedDict((i['device'], i) for i in fresh.get('inputs') or [])
    inputs = []
    for dev, i in old_inputs.items():
        j = OrderedDict(i)
        j.setdefault('collected_at', '')
        if dev in fresh_inputs:
            fi = fresh_inputs[dev]
            j['format'] = fi['format']
            j['records'] = fi['records']
            j['collected_at'] = stamp
        inputs.append(j)
    for dev, fi in fresh_inputs.items():
        if dev not in old_inputs:
            j = OrderedDict(fi)
            j['collected_at'] = stamp
            inputs.append(j)

    # Guarda de seguranca: o merge nunca pode remover o que ja existia.
    missing_devs = set(old_devs) - set(devices)
    missing_inputs = set(old_inputs) - {i['device'] for i in inputs}
    missing_edges = {edge_key(e) for e in old_edges} - {edge_key(e) for e in edges}
    if missing_devs or missing_edges or missing_inputs:
        raise RuntimeError('merge inconsistente: dados antigos seriam removidos '
                           '(devices=%d edges=%d inputs=%d)' % (
                               len(missing_devs), len(missing_edges), len(missing_inputs)))

    merged = OrderedDict([
        ('source', _merge_source(old.get('source', ''), fresh.get('source', ''))),
        ('collected_at', stamp),
        ('inputs', inputs),
        ('devices', devices),
        ('edges', edges),
    ])
    merged['servers_guess'] = build_servers(merged)
    return merged


# --------------------------------------------------------------------------- #
# Heuristica: pares de NICs dual-port virando "provavel servidor"
# --------------------------------------------------------------------------- #
def mac_int(dev) -> int:
    hx = re.sub(r'[^0-9a-fA-F]', '', dev.get('mac') or dev.get('name', ''))
    try:
        return int(hx[-12:], 16) if len(hx) >= 12 else -1
    except ValueError:
        return -1


ENDPOINT_ORDER = {'alom': 0, 'nic': 1, 'dcbx': 1, 'emulex': 2, 'ap': 3}


def build_servers(topo):
    """Agrupa endpoints de servidor em grupos provaveis.

    - NICs com MACs consecutivos (XOR 1), mesmo modelo e mesmo peer = 1 grupo dual-port.
    - Um dispositivo com varias portas (ex.: ALOM/iLO, mesmo Chassis ID) = 1 grupo.
    - Demais = grupo de 1 porta.
    """
    devs, edges = topo['devices'], topo['edges']
    links = OrderedDict()
    for e in edges:
        if e['kind'] != 'nic':
            continue
        nid = e['a'] if devs[e['a']]['is_nic'] else e['b']
        links.setdefault(nid, []).append(e)

    def parts(e, nid):
        if e['a'] == nid:
            return e['a_port_short'], e['b'], e['b_port_short']
        return e['b_port_short'], e['a'], e['a_port_short']

    def mac_of(nid):
        return devs[nid].get('mac') or devs[nid]['name'].split(' ', 1)[-1]

    nids = sorted(links, key=lambda n: mac_int(devs[n]))
    used, raw = set(), []

    def make_group(members):
        used.update(members)
        ups, ips, peer_id = [], [], None
        for nid in members:
            dev = devs[nid]
            for e in links[nid]:
                nic_port, p_id, p_port = parts(e, nid)
                ups.append(OrderedDict([
                    ('nic', nid), ('peer', p_id), ('peer_port', p_port),
                    ('nic_port', nic_port), ('mac', nic_port if is_mac(nic_port) else mac_of(nid)),
                ]))
                peer_id = p_id
            for ip in dev['mgmt_ips']:
                if ip not in ips:
                    ips.append(ip)
        dev0 = devs[members[0]]
        sub = dev0['subtype'] or dev0['kind']
        raw.append({'members': list(members), 'uplinks': ups, 'ips': ips,
                    'subtype': sub, 'peer': peer_id,
                    'macs': [u['mac'] for u in ups]})

    for nid in nids:
        if nid in used:
            continue
        dev = devs[nid]
        partner = None
        if (len(links[nid]) == 1 and dev['kind'] == 'nic' and dev['subtype'] not in ('alom',)
                and dev['model'] and dev['model'] != 'Unknown'):
            for other in nids:
                if other == nid or other in used or len(links[other]) != 1:
                    continue
                d2 = devs[other]
                if d2['kind'] != 'nic' or d2['subtype'] == 'alom':
                    continue
                if d2['model'] != dev['model'] or d2['vendor'] != dev['vendor']:
                    continue
                if mac_int(d2) ^ mac_int(dev) != 1:
                    continue
                if parts(links[nid][0], nid)[1] != parts(links[other][0], other)[1]:
                    continue
                partner = other
                break
        make_group([nid] + ([partner] if partner else []))

    by_peer = OrderedDict()
    for g in raw:
        by_peer.setdefault(g['peer'], []).append(g)
    peer_order = sorted(by_peer, key=lambda p: (0 if p == 'JVE-TOR-Q9' else 1, short_dev(p)))
    counters, groups = {}, []
    for peer in peer_order:
        gs = by_peer[peer]
        gs.sort(key=lambda g: (ENDPOINT_ORDER.get(g['subtype'], 9),
                               g['macs'][0] if g['macs'] else ''))
        # SRV = peer cujos grupos sao todos NIC (ex.: Q9, Q12); EP = demais (iLO/AP/Emulex/DCBX)
        prefix = 'SRV' if all(g['subtype'] == 'nic' for g in gs) else 'EP'
        for g in gs:
            counters[prefix] = counters.get(prefix, 0) + 1
            dev0 = devs[g['members'][0]]
            groups.append(OrderedDict([
                ('id', '%s%02d' % (prefix, counters[prefix])),
                ('peer', g['peer']),
                ('peer_short', short_dev(g['peer'])),
                ('subtype', g['subtype']),
                ('members', g['members']),
                ('macs', g['macs']),
                ('model', dev0['model']),
                ('vendor', dev0['vendor']),
                ('dual', len(g['uplinks']) > 1),
                ('ports', len(g['uplinks'])),
                ('mgmt_ips', g['ips']),
                ('uplinks', g['uplinks']),
            ]))
    return groups


# --------------------------------------------------------------------------- #
# Helpers de apresentacao
# --------------------------------------------------------------------------- #
VENDOR_STYLE = {
    'Huawei':   ('#DCFCE7', '#16A34A'),
    'HPE':      ('#E8F5E9', '#2E7D32'),
    'Datacom':  ('#F3E5F5', '#6A1B9A'),
    'Fortinet': ('#FFEBEE', '#C62828'),
    'MikroTik': ('#FFF3E0', '#E65100'),
    'Dell':     ('#E8EAF6', '#283593'),
    'Broadcom': ('#FFF8E1', '#B45309'),
    'Unknown':  ('#FFFFFF', '#6B7280'),
}
NIC_MODEL_COLOR = {
    'Broadcom M225p':   ('#FFF8E1', '#F59E0B'),
    'Broadcom BCM57412': ('#E0F7FA', '#00838F'),
    'Broadcom BCM57412 OCP3': ('#E0F7FA', '#00838F'),
    'Broadcom P225p':   ('#F1F8E9', '#558B2F'),
}
ENDPOINT_STYLE = {
    'nic':   ('#FFF8E1', '#F59E0B'),
    'dcbx':  ('#ECEFF1', '#546E7A'),
    'emulex': ('#E8EAF6', '#3949AB'),
    'alom':  ('#FCE4EC', '#AD1457'),
    'ap':    ('#F5F5F5', '#616161'),
}


def node_colors(dev):
    if dev['is_nic']:
        return NIC_MODEL_COLOR.get(dev['model'], ('#F3F4F6', '#6B7280'))
    return VENDOR_STYLE.get(dev['vendor'], VENDOR_STYLE['Unknown'])


def dev_label(devs, key):
    d = devs.get(key)
    if not d:
        return key
    if d['is_nic']:
        return 'NIC ' + (d['chassis_ids'][0] if d['chassis_ids'] else key)
    return key


def short_dev(name: str) -> str:
    explicit = {
        'JVE-TOR-Q9': 'Q9',
        'JVE-DC-M13-TOR-STK-01': 'M13',
        'JVE-DC-Q13-TOR-STK-01': 'Q13',
        'JVE-DC-F13-TOR-STK-01': 'F13',
        'JVE-DC-HUAWEI-PE01': 'PE01',
        'JVE-DC-HUAWEI-P01': 'P01',
        'JVE-DC-HUAWEI-EDGE01-A': 'EDGE01-A',
        'JVE-DC-HUAWEI-EDGE02-B': 'EDGE02-B',
        'JVE-DC-T28-DM4270-A1': 'T28',
        'JVE-DC-T25-DM4270-B1': 'T25',
        'JVE-DC-T28-DM4100-A': 'T28-DM4100',
        'JVE-DC-T25-DM4100-B': 'T25-DM4100',
        'JVE-DC-Q12-TOR-01': 'Q12',
        'JVE-DC-Q02-TOR-STK-01': 'Q02-01',
        'JVE-DC-Q02-TOR-STK-02': 'Q02-02',
        'JVE-DC-J02-TOR-01': 'J02',
        'JVE-DC-J11-TOR-STK-01': 'J11',
        'JVE-DC-T28-DM4270-A2': 'T28-A2',
        'JVE-DC-T25-DM4270-B2': 'T25-B2',
        'SW-HPE5520HI-IRF': 'SW5520',
        'FortiGate-100F-cPanel': 'FortiGate-100F',
        'FGT200F-APPLICATION-JVE-MASTER.brasiltecpar.com.br': 'FGT200F-MASTER',
        'FGT200F-APPLICATION-JVE-SLAVE.brasiltecpar.com.br': 'FGT200F-SLAVE',
        'FW-FORTIGATE-JVE-VPN.brasiltecpar.com.br': 'FW-FORTIGATE-VPN',
    }
    if name in explicit:
        return explicit[name]
    if (name or '').startswith('unknown:'):
        return 'Desc. ' + name.split(':', 1)[1]
    m = re.match(r'^FGT200F-[A-Z]+-JVE-([A-Z]+)', name or '')
    if m:
        return 'FGT200F-' + m.group(1)
    return name


def html_escape(s) -> str:
    return (str(s or '').replace('&', '&amp;').replace('<', '&lt;')
            .replace('>', '&gt;').replace('"', '&quot;'))


def html_table(rows, left=False):
    out = []
    for r in rows:
        out.append('<TR><TD%s>%s</TD></TR>' % (' ALIGN="LEFT"' if left else '', r))
    return ('<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" '
            'CELLPADDING="1">%s</TABLE>>' % ''.join(out))


def stack_notes(dev_id, edges):
    notes = []
    for e in edges:
        if e['kind'] == 'stack' and e['a'] == dev_id:
            notes.append('IRF/stack: %s ↔ %s' % (e['a_port_short'], e['b_port_short']))
    return notes


def lag_note(group):
    """Resumo de LAG anunciado pelo(s) vizinho(s) num grupo de enlaces."""
    by_dev = OrderedDict()
    for e in group:
        for dev, info in e['lag'].items():
            if (info.get('enabled') or '').lower() != 'yes':
                continue
            if not info.get('id'):
                continue
            by_dev.setdefault(dev, set()).add(info['id'])
    parts = []
    for dev, ids in by_dev.items():
        parts.append('%s id %s' % (short_dev(dev), '/'.join(sorted(ids))))
    return 'LAG: ' + ' · '.join(parts) if parts else ''


def group_infra_edges(topo):
    devs, edges = topo['devices'], topo['edges']
    pairs = OrderedDict()
    for e in edges:
        if e['kind'] in ('infra', 'firewall'):
            key = tuple(sorted([e['a'], e['b']]))
            pairs.setdefault(key, []).append(e)
    out = []
    for (x, y), grp in pairs.items():
        lines = []
        for e in grp:
            if e['a'] == x:
                pa, pb = e['a_port_short'], e['b_port_short']
            else:
                pa, pb = e['b_port_short'], e['a_port_short']
            txt = '%s ↔ %s' % (pa, pb)
            if e['speed']:
                txt += ' · ' + e['speed']
            lines.append(txt)
        out.append({'x': x, 'y': y, 'links': grp, 'lines': lines,
                    'confirmed': all(e['confirmed'] for e in grp),
                    'lag': lag_note(grp),
                    'speed': sorted({e['speed'] for e in grp if e['speed']})})
    return out


# --------------------------------------------------------------------------- #
# Mapa unico L2 (LLDP) em Graphviz DOT
# --------------------------------------------------------------------------- #
Q9 = 'JVE-TOR-Q9'
M13 = 'JVE-DC-M13-TOR-STK-01'
Q13 = 'JVE-DC-Q13-TOR-STK-01'
F13 = 'JVE-DC-F13-TOR-STK-01'
Q12 = 'JVE-DC-Q12-TOR-01'
Q02A = 'JVE-DC-Q02-TOR-STK-01'
Q02B = 'JVE-DC-Q02-TOR-STK-02'
J02 = 'JVE-DC-J02-TOR-01'
J11 = 'JVE-DC-J11-TOR-STK-01'
T28A2 = 'JVE-DC-T28-DM4270-A2'
T25B2 = 'JVE-DC-T25-DM4270-B2'
PE01 = 'JVE-DC-HUAWEI-PE01'
P01 = 'JVE-DC-HUAWEI-P01'
T28 = 'JVE-DC-T28-DM4270-A1'
T25 = 'JVE-DC-T25-DM4270-B1'
T28DM4100 = 'JVE-DC-T28-DM4100-A'
T25DM4100 = 'JVE-DC-T25-DM4100-B'
AVT = 'AVT-DC-BECOMEX-JVE'
FGA = 'FORTIGATE_A'
FGB = 'FORTIGATE_B'
ARUBA = 'ARUBA-STK-DC'
SWAG = 'SWAG-JVE45'
SW01 = 'sw01.jve.w8telecom'
SWCORE = 'sw-core-jve_dc-avato'
FWVPN = 'FW-FORTIGATE-JVE-VPN.brasiltecpar.com.br'
SW5520 = 'SW-HPE5520HI-IRF'
SWFARM = 'SW-FARM'
EDGE01A = 'JVE-DC-HUAWEI-EDGE01-A'
EDGE02B = 'JVE-DC-HUAWEI-EDGE02-B'
FGT100 = 'FortiGate-100F-cPanel'
FGTM = 'FGT200F-APPLICATION-JVE-MASTER.brasiltecpar.com.br'
FGTS = 'FGT200F-APPLICATION-JVE-SLAVE.brasiltecpar.com.br'

# Layout apenas visual do mapa (sem rotulos de camada/arquitetura)
BORDER_TOP = [T28DM4100, EDGE01A, EDGE02B, FGTM, FGTS]
EXTERNOS = ['ij-router-avato', 'sw-dm-ciser_avato', 'CORE_NEOGRID',
            'JSPSA250211', 'JSPSA250210', 'CISSWDELL02']
SPINE_ORDER = ['EXTERNOS_PANEL', PE01, M13]
LEAF_ORDER = [P01, Q9, T28, T25, Q13, F13, SW5520]
# Sem rotulos de camada/arquitetura: a posicao no diagrama e apenas visual.
ROLE = {}
DEV_NOTE = {
    SW5520: 'IRF provável: 2 membros (portas 1/0/24 e 2/0/24)',
    SWFARM: 'IRF provável: 2 membros (portas 1/0/x e 2/0/x)',
    'sw-dm-ciser_avato': 'Sem System description no LLDP',
}
RANK_OF = {}
for _s in BORDER_TOP:
    RANK_OF[_s] = 0
for _s in [PE01, M13] + EXTERNOS:
    RANK_OF[_s] = 1
for _s in LEAF_ORDER:
    RANK_OF[_s] = 2
RANK_OF[FGT100] = 3
RANK_OF[SWFARM] = 3
for _s in (Q02A, Q02B, J02, T28A2, T25B2, AVT):
    RANK_OF[_s] = 3
for _s in (J11, T25DM4100, FGA, FGB, ARUBA):
    RANK_OF[_s] = 4
SERVER_COLS = 3
OTHER_COLS = 2

# Equipamentos de cliente (EDD): vistos apenas como vizinhos, sem coleta propria,
# fora do nucleo principal. Ficam resumidos no grupo EDD.
EDD_EXCLUDE = (set(BORDER_TOP) | {PE01, M13, FGT100, SWFARM} | set(LEAF_ORDER) |
               set(EXTERNOS) |
               {Q12, SWAG, SW01, SWCORE, FWVPN, Q02A, Q02B, J02, J11,
                T28A2, T25B2, T25DM4100, AVT, FGA, FGB, ARUBA, 'CTSVS0003M'})


def is_edd_device(topo, sid):
    d = (topo.get('devices') or {}).get(sid)
    if not d or d.get('is_nic'):
        return False
    return (not d.get('local_chunks') and sid not in EXTERNOS and sid not in EDD_EXCLUDE)


def edd_device_ids(topo):
    return [sid for sid, d in (topo.get('devices') or {}).items() if is_edd_device(topo, sid)]


def edge_attrs(confirmed, extra=''):
    if confirmed:
        return 'penwidth=1.9, color="#374151"' + extra
    return 'penwidth=1.2, style=dashed, color="#9CA3AF"' + extra


def esc(s):
    return html_escape(s)


def short_model(m):
    return (m or '').replace('Broadcom ', '')


def group_colors(g):
    if g['subtype'] == 'nic' and g['model'] in NIC_MODEL_COLOR:
        return NIC_MODEL_COLOR[g['model']]
    return ENDPOINT_STYLE.get(g['subtype'], ('#F3F4F6', '#6B7280'))


def key_stats(topo):
    devs, edges, sg = topo['devices'], topo['edges'], topo['servers_guess']
    n_nic = sum(1 for e in edges if e['kind'] == 'nic')
    n_ap = sum(g['ports'] for g in sg if g['subtype'] == 'ap')
    n_sw = sum(1 for e in edges if e['kind'] in ('infra', 'firewall'))
    n_stack = sum(1 for e in edges if e['kind'] == 'stack')
    seen, n_extra = Counter(), 0
    for e in edges:
        if e['kind'] not in ('infra', 'firewall'):
            continue
        for dev, port, peer in ((e['a'], e['a_port'], e['b']), (e['b'], e['b_port'], e['a'])):
            seen[(dev, canon_port(port), peer)] += 1
            if seen[(dev, canon_port(port), peer)] > 1:
                n_extra += 1
    dual = sum(1 for g in sg if g['dual'])
    return {'devices': sum(1 for d in devs.values() if not d['is_nic']),
            'endpoints': n_nic, 'nic_ports': n_nic - n_ap, 'ap_ports': n_ap,
            'groups': len(sg), 'dual': dual, 'single': len(sg) - dual,
            'sw_links': n_sw, 'sw_extra': n_extra, 'stack': n_stack,
            'total': n_nic + n_sw + n_stack}


def header_html(topo):
    s = key_stats(topo)
    src = ', '.join(short_dev(i['device']) for i in topo['inputs'])
    title = '<B>Mapa da rede — LLDP</B>'
    l1 = ('%d dispositivos de rede · %d portas de endpoint (%d NIC/ALOM + %d AP Wi-Fi) em %d grupos prováveis '
          '(%d duplos + %d avulsos)' %
          (s['devices'], s['endpoints'], s['nic_ports'], s['ap_ports'], s['groups'], s['dual'], s['single']))
    l2 = ('%d enlaces lógicos = %d endpoints + %d enlaces L2 físicos + %d subinterface VLAN + %d IRF · amostra LLDP: %s' %
          (s['total'], s['endpoints'], s['sw_links'] - s['sw_extra'], s['sw_extra'], s['stack'], src))
    return ('<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" CELLPADDING="2">'
            '<TR><TD ALIGN="CENTER"><FONT POINT-SIZE="20">%s</FONT></TD></TR>'
            '<TR><TD ALIGN="CENTER"><FONT POINT-SIZE="10.5" COLOR="#374151">%s</FONT></TD></TR>'
            '<TR><TD ALIGN="CENTER"><FONT POINT-SIZE="10" COLOR="#4B5563">%s</FONT></TD></TR>'
            '</TABLE>>' % (title, esc(l1), esc(l2)))


def stack_notes(dev_id, edges):
    notes = []
    for e in edges:
        if e['kind'] == 'stack' and e['a'] == dev_id:
            notes.append('IRF: %s ↔ %s' % (e['a_port_short'], e['b_port_short']))
    return notes


def infra_card_html(topo, dev):
    sid = dev['id']
    short = short_dev(sid)
    rows = []
    head = '<B>%s</B>' % esc(short)
    if (dev['name'] != short and sid not in (FGTM, FGTS, FWVPN)
            and not dev['name'].startswith(short) and not short.startswith(dev['name'])):
        head += '  <FONT POINT-SIZE="8.6" COLOR="#374151">%s</FONT>' % esc(dev['name'])
    rows.append(head)
    sub = ((dev.get('vendor') or '') + ' ' + (dev.get('model') or '')).strip()
    if sub:
        rows.append('<FONT POINT-SIZE="9.2">%s</FONT>' % esc(sub))
    if dev['mgmt_ips']:
        rows.append('<FONT POINT-SIZE="8.8" FACE="Menlo" COLOR="#374151">%s</FONT>' %
                    esc(' · '.join(dev['mgmt_ips'])))
    for n in stack_notes(sid, topo['edges']):
        rows.append('<FONT POINT-SIZE="8.1" COLOR="#4B5563"><I>%s</I></FONT>' % esc(n))
    note = DEV_NOTE.get(sid)
    if note:
        rows.append('<FONT POINT-SIZE="8.1" COLOR="#4B5563"><I>%s</I></FONT>' % esc(note))
    return html_table(rows)


def edd_card_html(topo, edd_ids):
    devs = topo['devices']
    c = Counter()
    for sid in edd_ids:
        d = devs.get(sid, {})
        c[(d.get('model') or d.get('short') or 'modelo não informado')] += 1
    top = ' · '.join('%s %d' % (m, n) for m, n in sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[:4])
    if len(c) > 4:
        top += ' · …'
    rows = [
        '<B>EDD</B> <FONT POINT-SIZE="8.4" COLOR="#4B5563">· %d equipamentos</FONT>' % len(edd_ids),
        '<FONT POINT-SIZE="8.2" COLOR="#374151">endpoints de clientes (agrupados)</FONT>',
    ]
    if top:
        rows.append('<FONT POINT-SIZE="7.8" COLOR="#6B7280">%s</FONT>' % esc(top))
    return html_table(rows)


def group_card_html(g):
    sub = g['subtype']
    rows = []
    if sub == 'nic':
        kind = 'dual-port' if g['dual'] else 'NIC avulsa'
    elif sub == 'alom':
        kind = 'iLO/ALOM · %d portas' % g['ports']
    elif sub == 'dcbx':
        kind = 'NIC DCBX · 1 porta'
    elif sub == 'emulex':
        kind = 'Emulex · 1 porta'
    elif sub == 'ap':
        kind = 'AP Wi-Fi · 1 porta'
    else:
        kind = '%d porta(s)' % g['ports']
    rows.append('<B>%s</B> <FONT POINT-SIZE="8.2" COLOR="#4B5563">· %s</FONT>' % (esc(g['id']), esc(kind)))
    for mac in g['macs']:
        rows.append('<FONT POINT-SIZE="8.2" FACE="Menlo">%s</FONT>' % esc(mac))
    if sub == 'nic':
        for _ in range(len(g['macs']), 2):
            rows.append('<FONT POINT-SIZE="8.2" COLOR="#FFFFFF">.</FONT>')
    ports = ' + '.join(u['peer_port'] for u in g['uplinks'])
    if sub == 'nic':
        rows.append('<FONT POINT-SIZE="8.2" COLOR="#374151">%s · %s: %s</FONT>' %
                    (esc(short_model(g['model'])), esc(g['peer_short']), esc(ports)))
    else:
        model_txt = {'alom': ('ALOM · ' + g['model']) if g['model'] else 'ALOM / iLO',
                     'dcbx': 'NIC DCBX (s/ System Name)',
                     'emulex': g['model'] or 'Emulex',
                     'ap': g['model'] or 'AP Wi-Fi'}.get(sub, '')
        if model_txt:
            rows.append('<FONT POINT-SIZE="8.2" COLOR="#374151">%s</FONT>' % esc(model_txt))
        line = '%s: %s' % (g['peer_short'], ports)
        if g['mgmt_ips']:
            line = '%s · %s' % (', '.join(g['mgmt_ips']), line)
        rows.append('<FONT POINT-SIZE="8.2" COLOR="#374151">%s</FONT>' % esc(line))
    return html_table(rows)


def nic_desc_summary(topo, peer):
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
    return 'descrição das portas: ' + ' · '.join('%s %d' % (d, n) for d, n in order)


def cluster_subtypes(groups):
    labels = [('alom', 'iLO/ALOM'), ('dcbx', 'NIC DCBX'), ('emulex', 'Emulex'), ('ap', 'AP Wi-Fi'), ('nic', 'NIC')]
    parts = []
    for k, label in labels:
        gs = [g for g in groups if g['subtype'] == k]
        if not gs:
            continue
        ports = sum(g['ports'] for g in gs)
        parts.append('%d %s%s' % (len(gs), label, (' (%d portas)' % ports) if ports > len(gs) else ''))
    return ' · '.join(parts)


def cluster_title(peer, groups):
    ports = sum(g['ports'] for g in groups)
    dual = sum(1 for g in groups if g['dual'])
    single = len(groups) - dual
    short = short_dev(peer)
    if all(g['subtype'] == 'nic' for g in groups):
        head = '<B>SRV · servidores prováveis no %s</B>' % esc(short)
        return '%s — %d portas NIC em %d grupos (%d dual-port + %d NICs avulsas)' % (
            head, ports, len(groups), dual, single)
    head = '<B>EP · endpoints no %s</B>' % esc(short)
    return '%s — %d portas em %d grupos (%s)' % (head, ports, len(groups), esc(cluster_subtypes(groups)))


def grouped_pairs(topo):
    pairs = OrderedDict()
    for e in topo['edges']:
        if e['kind'] not in ('infra', 'firewall'):
            continue
        pairs.setdefault(tuple(sorted([e['a'], e['b']])), []).append(e)
    return pairs


def pair_edge_html(topo, top, bottom):
    grp = [e for e in topo['edges']
           if e['kind'] in ('infra', 'firewall') and {e['a'], e['b']} == {top, bottom}]
    rows = []
    lag = lag_note(grp)
    if lag:
        rows.append('<B>%s</B>' % esc(lag))
    local_seen = Counter()
    for e in grp:
        if e['a'] == top:
            pa, pb, lk = e['a_port_short'], e['b_port_short'], canon_port(e['a_port'])
        else:
            pa, pb, lk = e['b_port_short'], e['a_port_short'], canon_port(e['b_port'])
        txt = '%s ↔ %s' % (pa, pb)
        if e['speed']:
            txt += ' · ' + e['speed']
        local_seen[lk] += 1
        if local_seen[lk] > 1:
            txt += ' (2º vizinho na mesma porta)'
        rows.append(esc(txt))
    return grp, html_table(rows)


def externos_panel_html(topo):
    devs, edges = topo['devices'], topo['edges']
    rows = ['<TR><TD COLSPAN="4" ALIGN="LEFT" BGCOLOR="#EEF2FF">'
            '<B>PARES L2 EXTERNOS</B> <FONT POINT-SIZE="8.4" COLOR="#4B5563">'
            '— vistos só pelo PE01 · 1 enlace físico cada (tracejados)</FONT></TD></TR>']
    hdr = ''.join('<TD ALIGN="LEFT"><FONT POINT-SIZE="8" COLOR="#6B7280"><B>%s</B></FONT></TD>' % h
                  for h in ('dispositivo', 'modelo', 'IP gerência', 'enlace (PE01 ↔ par)'))
    rows.append('<TR>%s</TR>' % hdr)
    for sid in EXTERNOS:
        d = devs.get(sid)
        if not d:
            continue
        _, col = node_colors(d)
        enl = [e for e in edges if e['kind'] in ('infra', 'firewall') and {e['a'], e['b']} == {PE01, sid}]
        lines, cnt = [], Counter()
        for e in enl:
            if e['a'] == PE01:
                pa, pb, lk = e['a_port_short'], e['b_port_short'], canon_port(e['a_port'])
            else:
                pa, pb, lk = e['b_port_short'], e['a_port_short'], canon_port(e['b_port'])
            t = '%s ↔ %s' % (pa, pb)
            if e['speed']:
                t += ' · ' + e['speed']
            cnt[lk] += 1
            if cnt[lk] > 1:
                t += ' <FONT COLOR="#6B7280">(2º vizinho na mesma porta)</FONT>'
            lines.append(t)
        model = ' '.join(x for x in ((d.get('vendor') or ''), (d.get('model') or '')) if x).strip() or '—'
        ip = ', '.join(d['mgmt_ips']) or '—'
        rows.append('<TR>'
                    '<TD ALIGN="LEFT"><FONT COLOR="%s"><B>■</B></FONT> <B>%s</B></TD>'
                    '<TD ALIGN="LEFT">%s</TD>'
                    '<TD ALIGN="LEFT"><FONT POINT-SIZE="8.4" FACE="Menlo">%s</FONT></TD>'
                    '<TD ALIGN="LEFT"><FONT POINT-SIZE="8.3">%s</FONT></TD></TR>'
                    % (col, esc(short_dev(sid)), esc(model), esc(ip), '<BR/>'.join(lines) or '—'))
    return ('<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" CELLPADDING="3">%s</TABLE>>'
            % ''.join(rows))


def legend_html(topo=None):
    def chip(color, text):
        return '<FONT COLOR="%s">■</FONT> %s' % (color, esc(text))

    inputs = ', '.join(short_dev(i['device']) for i in (topo or {}).get('inputs', [])) or 'Q9, M13, Q13, F13, PE01'
    confirmed = []
    if topo:
        for (x, y), grp in grouped_pairs(topo).items():
            if all(e['confirmed'] for e in grp):
                confirmed.append('%s↔%s' % (short_dev(x), short_dev(y)))
    confirmed_txt = ', '.join(confirmed) if confirmed else 'PE01↔Q9, Q9↔M13, M13↔Q13 e M13↔F13'
    edd_count = len(edd_device_ids(topo)) if topo else 0
    c1 = [
        '<B>Como ler</B>',
        '━━  visto nos dois lados (confirmado)',
        '┅┅  visto em um lado só (outro lado fora da amostra)',
        'Portas no rótulo: nó de cima ↔ nó de baixo',
        'Sem “· velocidade” = velocidade não informada no LLDP',
        'LAG: id anunciado pelo equipamento no LLDP',
        'IRF: enlace interno entre membros do stack (no nó)',
        'Subif VLAN: 2º vizinho LLDP na mesma porta física',
    ]
    c2 = [
        '<B>Mapa L2 — organização</B>',
        'A posição dos nós é apenas visual: não indica hierarquia nem fluxo',
        'Cores dos nós = fabricante; cartões = modelo/tipo do endpoint',
        'IRF: enlace interno entre membros do stack (no nó)',
        'LAG: id anunciado pelo equipamento no LLDP',
        'Subif VLAN / 2º vizinho: mesma porta física, anotado no enlace',
        'L2: enlaces Ethernet comutada; não representa VLANs nem rotas',
        chip('#16A34A', 'Huawei') + '  ' + chip('#2E7D32', 'HPE') + '  ' + chip('#6A1B9A', 'Datacom') +
        '  ' + chip('#C62828', 'Fortinet') + '  ' + chip('#E65100', 'MikroTik') + '  ' + chip('#283593', 'Dell'),
    ]
    c3 = [
        '<B>Endpoints e observações</B>',
        chip('#F59E0B', 'M225p') + '  ' + chip('#00838F', 'BCM57412 / OCP3') + '  ' + chip('#558B2F', 'P225p') +
        '  ' + chip('#3949AB', 'Emulex') + '  ' + chip('#AD1457', 'iLO/ALOM') +
        '  ' + chip('#546E7A', 'NIC DCBX') + '  ' + chip('#616161', 'AP'),
        'SRV = grupos NIC (MACs XOR 1 + mesmo modelo) no Q9/Q12/T25',
        'EP = endpoints do F13 e servidores HPE vistos no J11',
        'NIC DCBX = NIC de armazenamento (PFC/iSCSI) sem System Name',
        ('EDD = %d endpoints de clientes agrupados no nó EDD' % edd_count) if edd_count else 'EDD = endpoints de clientes',
        'Amostra LLDP: ' + inputs,
        'Confirmados (2 lados): ' + confirmed_txt,
        'Demais enlaces: vistos só de um lado (tracejados)',
        'Nomes SRV/EP/EDD são referência local deste mapa',
    ]

    def col(rows):
        cells = ''.join(
            '<TR><TD ALIGN="LEFT"><FONT POINT-SIZE="8.8">%s</FONT></TD></TR>' % r for r in rows)
        return ('<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="0" CELLPADDING="2">'
                '%s</TABLE>' % cells)

    return ('<<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="10" CELLPADDING="3">'
            '<TR><TD ALIGN="LEFT">%s</TD><TD ALIGN="LEFT">%s</TD><TD ALIGN="LEFT">%s</TD></TR>'
            '</TABLE>>' % (col(c1), col(c2), col(c3)))


def write_all_dot(topo, path: Path):
    """Mapa unico L2 (LLDP) com grupo EDD resumido e clusters de endpoints."""
    for sid in [PE01, M13, Q9, F13]:
        if sid not in topo['devices']:
            raise ValueError('dispositivo esperado ausente da topologia: %s' % sid)
    if not topo.get('servers_guess'):
        raise ValueError('nenhum grupo de endpoints encontrado em servers_guess')
    devs, edges = topo['devices'], topo['edges']
    edd_ids = set(edd_device_ids(topo))
    L = []
    L.append('digraph rede_l2 {')
    L.append('  graph [rankdir=TB, bgcolor="white", fontname="Helvetica", fontsize=10.5,')
    L.append('         splines=true, nodesep=0.10, ranksep=0.32, pad=0.30, newrank=true,')
    L.append('         compound=true, label=%s, labelloc=t, labeljust=c];' % header_html(topo))
    L.append('  node [fontname="Helvetica", fontsize=10, shape=box, style="rounded,filled",')
    L.append('        color="#6B7280", fillcolor="#FFFFFF", penwidth=1.2];')
    L.append('  edge [fontname="Helvetica", fontsize=8.9, color="#6B7280", fontcolor="#374151",')
    L.append('        dir=none, arrowsize=0.5];')

    # ---- nos de rede ----
    for sid, d in devs.items():
        if d['is_nic'] or sid in EXTERNOS or sid in edd_ids:
            continue  # externos no EXTERNOS_PANEL; EDD resumido em EDD_GROUP
        fill, col = node_colors(d)
        if d['kind'] == 'firewall':
            shape, style = 'hexagon', 'filled'
        else:
            shape, style = 'box', 'rounded,filled'
        L.append('  "%s" [label=%s, fillcolor="%s", color="%s", shape=%s, style="%s", penwidth=1.4];' %
                 (sid, infra_card_html(topo, d), fill, col, shape, style))

    # ---- painel de pares externos do PE01 (resumo em um no) ----
    L.append('  "EXTERNOS_PANEL" [label=%s, fillcolor="#FAFAFA", color="#9CA3AF", penwidth=1.2, fontsize=9];'
             % externos_panel_html(topo))

    # ---- grupo EDD (endpoints de clientes) resumido em um unico no ----
    if edd_ids:
        L.append('  "EDD_GROUP" [label=%s, fillcolor="#F5F3FF", color="#6D28D9", shape=box, style="rounded,filled", penwidth=1.4, fontsize=9];'
                 % edd_card_html(topo, sorted(edd_ids)))

    # ---- clusters de endpoints (Q9 -> SRV; F13 -> EP) ----
    sg = topo['servers_guess']
    ep_peers = OrderedDict()
    for g in sg:
        ep_peers.setdefault(g['peer'], []).append(g)
    cluster_of = OrderedDict((p, 'cluster_ep%d' % i) for i, p in enumerate(ep_peers))
    ep_rows = OrderedDict()
    for peer, groups in ep_peers.items():
        cname = cluster_of[peer]
        cols = SERVER_COLS if peer == Q9 else OTHER_COLS
        L.append('  subgraph %s {' % cname)
        L.append('    label=<<FONT POINT-SIZE="10.5">%s</FONT>>;' % cluster_title(peer, groups))
        L.append('    labeljust=l; fontcolor="#374151"; style="rounded,dashed";')
        L.append('    color="#9CA3AF"; bgcolor="#FCFCFD"; margin=12; penwidth=1.2;')
        for g in groups:
            fill, col = group_colors(g)
            L.append('    "%s" [label=%s, fillcolor="%s", color="%s", penwidth=1.1];' %
                     (g['id'], group_card_html(g), fill, col))
        rows = [groups[i:i + cols] for i in range(0, len(groups), cols)]
        for row in rows:
            for a, b in zip(row, row[1:]):
                L.append('    "%s" -> "%s" [style=invis, weight=200];' % (a['id'], b['id']))
            if len(row) > 1:
                L.append('    {rank=same; %s;}' % '; '.join('"%s"' % x['id'] for x in row))
        for r0, r1 in zip(rows, rows[1:]):
            for a, b in zip(r0, r1):
                L.append('    "%s" -> "%s" [style=invis, weight=100];' % (a['id'], b['id']))
        ep_rows[peer] = rows
        L.append('  }')

    # ---- enlaces L2 entre dispositivos de rede (pares agrupados) ----
    for (x, y), grp in grouped_pairs(topo).items():
        if x in EXTERNOS or y in EXTERNOS:
            continue  # resumidos no painel EXTERNOS_PANEL
        if x in edd_ids or y in edd_ids:
            continue  # resumidos em EDD_GROUP
        rx, ry = RANK_OF.get(x, 9), RANK_OF.get(y, 9)
        top, bottom = (x, y) if (rx, x) <= (ry, y) else (y, x)
        grp, label = pair_edge_html(topo, top, bottom)
        confirmed = all(e['confirmed'] for e in grp)
        L.append('  "%s" -> "%s" [%s, label=%s];' %
                 (top, bottom, edge_attrs(confirmed), label))

    # ---- enlaces agregados dos vizinhos para o grupo EDD ----
    if edd_ids:
        edd_agg = OrderedDict()
        for e in edges:
            if e['kind'] not in ('infra', 'firewall'):
                continue
            a_edd, b_edd = e['a'] in edd_ids, e['b'] in edd_ids
            if a_edd == b_edd:
                continue
            peer = e['b'] if a_edd else e['a']
            edd_dev = e['a'] if a_edd else e['b']
            rec = edd_agg.setdefault(peer, {'links': 0, 'devs': set()})
            rec['links'] += 1
            rec['devs'].add(edd_dev)
        for peer, rec in edd_agg.items():
            label = html_table([
                '<B>%d enlaces</B>' % rec['links'],
                '<FONT POINT-SIZE="8">%d equipamentos EDD</FONT>' % len(rec['devs']),
            ])
            L.append('  "%s" -> "EDD_GROUP" [%s, label=%s];' %
                     (peer, edge_attrs(False), label))

    # ---- painel de externos -> PE01 ----
    L.append('  "EXTERNOS_PANEL" -> "%s" [penwidth=1.2, style=dashed, color="#9CA3AF", label=%s];' %
             (PE01, html_table(['<B>6 pares · 7 enlaces L2</B>',
                                '<FONT POINT-SIZE="8">1 subinterface VLAN</FONT>'])))

    # ---- peers -> clusters de endpoints ----
    for peer, groups in ep_peers.items():
        rows = ep_rows[peer]
        target = rows[0][len(rows[0]) // 2]['id']
        ports = sum(g['ports'] for g in groups)
        if all(g['subtype'] == 'nic' for g in groups):
            sub_txt = nic_desc_summary(topo, peer)
        else:
            sub_txt = cluster_subtypes(groups)
        label = html_table(['<B>%d portas · %d grupos</B>' % (ports, len(groups)),
                            '<FONT POINT-SIZE="8">%s</FONT>' % esc(sub_txt)])
        L.append('  "%s" -> "%s" [penwidth=1.3, style=dashed, color="#9CA3AF", lhead=%s, label=%s];' %
                 (peer, target, cluster_of[peer], label))

    # ---- ranks e ordem horizontal ----
    rows_fixed = [BORDER_TOP, SPINE_ORDER, LEAF_ORDER]
    for row in rows_fixed:
        row = [x for x in row if x in devs or x == 'EXTERNOS_PANEL']
        L.append('  {rank=same; %s;}' % '; '.join('"%s"' % x for x in row))
        for a, b in zip(row, row[1:]):
            L.append('  "%s" -> "%s" [style=invis, weight=60];' % (a, b))
    # linha 3: clusters de endpoints + FGT100 + SW-FARM
    row3 = []
    if Q9 in ep_rows:
        row3 += [x['id'] for x in ep_rows[Q9][0]]
    row3.append(FGT100)
    if F13 in ep_rows:
        row3 += [x['id'] for x in ep_rows[F13][0]]
    row3.append(SWFARM)
    row3 = [x for x in row3 if x in devs or any(x == g['id'] for g in sg)]
    L.append('  {rank=same; %s;}' % '; '.join('"%s"' % x for x in row3))
    for a, b in zip(row3, row3[1:]):
        L.append('  "%s" -> "%s" [style=invis, weight=30];' % (a, b))

    # novos equipamentos de nucleo/agregacao em linhas proprias e demais (leafs)
    # em grade compacta de linhas, para o mapa nao ficar quilometrico na horizontal
    fixed = (set(BORDER_TOP) | {PE01, M13, FGT100, SWFARM} | set(LEAF_ORDER) |
             set(EXTERNOS) | set(edd_ids))
    main_rows = [
        [Q12, SWAG, SW01, SWCORE, FWVPN, Q02A, Q02B, J02],
        [T28A2, T25B2, T25DM4100, AVT, ARUBA],
        [J11, FGA, FGB],
        ['CTSVS0003M'],
    ]
    prev_anchor = None
    for row in main_rows:
        row = [s for s in row if s in devs and s not in fixed]
        if not row:
            continue
        fixed.update(row)
        L.append('  {rank=same; %s;}' % '; '.join('"%s"' % x for x in row))
        for a, b in zip(row, row[1:]):
            L.append('  "%s" -> "%s" [style=invis, weight=20];' % (a, b))
        if prev_anchor:
            L.append('  "%s" -> "%s" [style=invis, weight=1];' % (prev_anchor, row[0]))
        prev_anchor = row[0]
    if edd_ids:
        L.append('  {rank=same; "EDD_GROUP";}')
        if prev_anchor:
            L.append('  "%s" -> "EDD_GROUP" [style=invis, weight=1];' % prev_anchor)
        prev_anchor = 'EDD_GROUP'
    extras = sorted((sid for sid, d in devs.items()
                     if not d['is_nic'] and sid not in fixed), key=short_dev)
    EXTRA_COLS = 8
    for ri in range(0, len(extras), EXTRA_COLS):
        row = extras[ri:ri + EXTRA_COLS]
        L.append('  {rank=same; %s;}' % '; '.join('"%s"' % x for x in row))
        for a, b in zip(row, row[1:]):
            L.append('  "%s" -> "%s" [style=invis, weight=20];' % (a, b))
        if prev_anchor:
            L.append('  "%s" -> "%s" [style=invis, weight=1];' % (prev_anchor, row[0]))
        prev_anchor = row[0]

    # ---- legenda abaixo da ultima linha do maior cluster ----
    L.append('  "LEGENDA" [shape=box, style="rounded,filled", fillcolor="#FFFBEB", '
             'color="#D97706", label=%s, fontsize=9];' % legend_html(topo))
    if ep_rows:
        last_peer = max(ep_rows, key=lambda p: len(ep_rows[p]))
        anchor = ep_rows[last_peer][-1][-1]['id']
        L.append('  "%s" -> "LEGENDA" [style=invis, weight=1];' % anchor)

    L.append('}')
    path.write_text('\n'.join(L) + '\n', encoding='utf-8')


# --------------------------------------------------------------------------- #
# CSV / JSON / relatorio
# --------------------------------------------------------------------------- #
def write_csvs(topo, outdir: Path):
    devs = topo['devices']
    with open(outdir / 'devices.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['id', 'name', 'kind', 'vendor', 'model', 'mgmt_ips', 'chassis_ids',
                    'seen_in_lldp', 'local_chunk', 'nic_port_desc', 'last_seen'])
        for d in devs.values():
            w.writerow([d['id'], d['name'], d['kind'], d['vendor'], d['model'],
                        ';'.join(d['mgmt_ips']), ';'.join(d['chassis_ids']),
                        'yes' if d['seen_in_lldp'] else 'no',
                        'yes' if d['local_chunks'] else 'no', d['nic_port_desc'],
                        d.get('last_seen', '')])
    with open(outdir / 'links.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['id', 'kind', 'status', 'device_a', 'port_a', 'device_b', 'port_b',
                    'speed', 'lag', 'observed_in', 'last_seen'])
        for e in topo['edges']:
            lag = '; '.join('%s:%s(%s)' % (short_dev(k), v.get('id', ''), v.get('enabled', ''))
                            for k, v in e['lag'].items())
            w.writerow([e['id'], e['kind'], e['status'],
                        dev_label(devs, e['a']), e['a_port'],
                        dev_label(devs, e['b']), e['b_port'],
                        e['speed'], lag, ';'.join(e['observed_in']),
                        e.get('last_seen', '')])


def write_report(topo, outdir: Path):
    devs, edges = topo['devices'], topo['edges']
    L = []
    L.append('# Mapa da rede — LLDP\n')
    L.append('Fonte: `%s`\n' % topo['source'])
    L.append('Mapa interativo (HTML único, funciona offline): `index.html` — abra no navegador ou sirva a pasta com '
             '`python3 -m http.server 8000 --directory out`.\n')
    L.append('Mapa único estático: `map_all.svg` (vetorial) / `map_all.png`.\n')
    if topo.get('collected_at'):
        L.append('Última coleta (execução): `%s`. Campos `last_seen` em `topology.json` '
                 'indicam quando cada dispositivo/enlace foi visto pela última vez.\n' % topo['collected_at'])
    edd_ids = edd_device_ids(topo)
    if edd_ids:
        L.append('Grupo **EDD (endpoints de clientes)**: %d equipamentos resumidos no diagrama; '
                 'detalhes completos nas tabelas abaixo e em `devices.csv`.\n' % len(edd_ids))
    L.append('## Entradas processadas\n')
    L.append('| Dispositivo (prompt) | Formato detectado | Registros | Coletado em |')
    L.append('|---|---|---|---|')
    for i in topo['inputs']:
        L.append('| %s | %s | %d | %s |' % (
            i['device'], i['format'], i['records'], i.get('collected_at') or '—'))

    L.append('\n## Dispositivos de rede\n')
    L.append('| Dispositivo | Tipo | Vendor | Modelo | IP(s) gerência | Chassis ID | Visto no LLDP de | Última coleta |')
    L.append('|---|---|---|---|---|---|---|---|')
    for d in devs.values():
        if d['is_nic']:
            continue
        seen_from = sorted({
            r for e in edges if d['id'] in (e['a'], e['b'])
            for r in e['observed_in'] if r != d['id']})
        L.append('| %s | %s | %s | %s | %s | %s | %s | %s |' % (
            d['name'], d['kind'], d['vendor'], d['model'],
            ', '.join(d['mgmt_ips']) or '—', ', '.join(d['chassis_ids']) or '—',
            ', '.join(short_dev(x) for x in seen_from) or '—',
            d.get('last_seen') or '—'))

    L.append('\n## Enlaces entre dispositivos de rede\n')
    L.append('| A | B | Portas (A ↔ B) | Vel. | Status | LAG |')
    L.append('|---|---|---|---|---|---|')
    for g in group_infra_edges(topo):
        L.append('| %s | %s | %s | %s | %s | %s |' % (
            short_dev(g['x']), short_dev(g['y']), '<br>'.join(g['lines']),
            '/'.join(g['speed']) or '—',
            'bidirecional' if g['confirmed'] else 'um lado',
            g['lag'] or '—'))

    L.append('\n## Enlaces de stack / IRF (mesmo hostname)\n')
    L.append('| Dispositivo | Porta A | Porta B | Status |')
    L.append('|---|---|---|---|')
    for e in edges:
        if e['kind'] == 'stack':
            L.append('| %s | %s | %s | %s |' % (short_dev(e['a']), e['a_port'], e['b_port'], e['status']))

    L.append('\n## Endpoints (NICs, iLO/ALOM, NICs DCBX, Emulex e APs)\n')
    nic_edges = [e for e in edges if e['kind'] == 'nic']
    L.append('Total de portas de endpoint: **%d**\n' % len(nic_edges))
    c = Counter()
    for e in nic_edges:
        nid = e['a'] if devs[e['a']]['is_nic'] else e['b']
        c[(devs[nid]['subtype'], devs[nid]['model'])] += 1
    L.append('| Subtipo | Modelo | Portas |')
    L.append('|---|---|---|')
    for (st, m), n in sorted(c.items(), key=lambda x: (-x[1], x[0])):
        L.append('| %s | %s | %d |' % (st, m, n))
    L.append('\nAgrupamento heurístico em `topology.json` -> `servers_guess`:')
    L.append('NIC com MACs consecutivos (XOR 1) + mesmo modelo + mesmo peer = 1 grupo dual-port;')
    L.append('iLO/ALOM agrupado pelo Chassis ID (mesmo equipamento); demais = 1 porta cada.\n')
    L.append('| Ref. (peer) | Subtipo | MACs | Modelo | Portas no switch |')
    L.append('|---|---|---|---|---|')
    for s in topo['servers_guess']:
        ups = ', '.join('%s:%s' % (short_dev(u['peer']), u['peer_port']) for u in s['uplinks'])
        kind = 'dual-port' if s['dual'] else '1 porta'
        L.append('| %s (%s) [%s] | %s | %s | %s | %s |' % (
            s['id'], short_dev(s['peer']), kind, s['subtype'],
            ' + '.join(s['macs']), s['model'], ups))
    (outdir / 'REPORT.md').write_text('\n'.join(L) + '\n', encoding='utf-8')


# --------------------------------------------------------------------------- #
# Render
# --------------------------------------------------------------------------- #
def render_dot(dot_path: Path, unflatten_levels=None):
    if not shutil.which('dot'):
        print('[aviso] graphviz (dot) nao encontrado; gerando apenas .dot', file=sys.stderr)
        return
    data = None
    dot_src = str(dot_path)
    if unflatten_levels and shutil.which('unflatten'):
        data = subprocess.run(
            ['unflatten', '-l', str(unflatten_levels), '-f', '-c', '6', dot_src],
            stdout=subprocess.PIPE, check=True).stdout
        dot_src = '-'
    for fmt in ('svg', 'png'):
        out = dot_path.with_suffix('.' + fmt)
        cmd = ['dot', '-T' + fmt]
        if fmt == 'png':
            cmd.append('-Gdpi=90')
        if data is not None:
            cmd += ['-o', str(out)]
            res = subprocess.run(cmd, input=data)
        else:
            cmd += [dot_src, '-o', str(out)]
            res = subprocess.run(cmd)
        if res.returncode != 0:
            raise RuntimeError('dot falhou para %s (%s)' % (dot_path, fmt))


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def main(argv=None):
    ap = argparse.ArgumentParser(description='Parser LLDP (Huawei/Comware/DCN) -> topologia e mapas')
    ap.add_argument('inputs', nargs='+', help='arquivo(s) com saidas LLDP (com prompts <HOST>)')
    ap.add_argument('--outdir', default='out')
    ap.add_argument('--no-render', action='store_true')
    ap.add_argument('--fresh', action='store_true',
                    help='ignora topology.json existente e regera do zero (destrutivo)')
    ap.add_argument('--allow-empty', action='store_true',
                    help='nao falha quando um bloco/entrada nao produz vizinhos')
    ap.add_argument('--collected-at', default='',
                    help='timestamp a gravar em collected_at/last_seen (padrao: agora)')
    args = ap.parse_args(argv)

    srcs = [Path(x) for x in args.inputs]
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    try:
        parts, src_names = [], []
        for src in srcs:
            t = src.read_text(encoding='utf-8', errors='replace')
            if not t.endswith('\n'):
                t += '\n'
            parts.append(t)
            src_names.append(src.name)
        text = '\n'.join(parts)
        fresh = build_topology(text, ' + '.join(src_names), allow_empty=args.allow_empty)
        stamp = args.collected_at or datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        topo_path = outdir / 'topology.json'
        existing = None
        if not args.fresh and topo_path.exists():
            try:
                existing = json.loads(topo_path.read_text(encoding='utf-8'))
            except (ValueError, OSError) as exc:
                raise RuntimeError('nao foi possivel ler %s existente: %s' % (topo_path, exc))
            if not isinstance(existing, dict) or 'devices' not in existing or 'edges' not in existing:
                raise RuntimeError('%s existente nao parece um topology.json valido; use --fresh para regenerar'
                                   % topo_path)
        topo = merge_topologies(existing, fresh, stamp)

        # escrita atomica do JSON mestre
        tmp = topo_path.with_name(topo_path.name + '.tmp')
        tmp.write_text(json.dumps(topo, ensure_ascii=False, indent=2), encoding='utf-8')
        tmp.replace(topo_path)
        write_csvs(topo, outdir)
        write_report(topo, outdir)
        write_all_dot(topo, outdir / 'map_all.dot')
        import build_web
        build_web.write_web(topo, outdir / 'index.html')
        if not args.no_render:
            render_dot(outdir / 'map_all.dot')
    except (ValueError, OSError, RuntimeError) as exc:
        print('[erro] %s' % exc, file=sys.stderr)
        return 1

    # ---------------- resumo no stdout ----------------
    devs, edges = topo['devices'], topo['edges']
    merged_note = ' (merge com existente)' if existing is not None else ''
    print('Execucao %s%s' % (stamp, merged_note))
    print('\nEntradas:')
    for i in topo['inputs']:
        print('  <%s>  %-17s %3d vizinhos  %s' % (
            i['device'], i['format'], i['records'], i.get('collected_at') or '-'))
    print('\nDispositivos:')
    for d in devs.values():
        if d['is_nic']:
            continue
        print('  %-26s %-8s %-26s %-10s %s' % (
            d['name'], d['vendor'], d['model'], d.get('last_seen') or '-',
            ', '.join(d['mgmt_ips']) or '-'))
    kinds = Counter(e['kind'] for e in edges)
    print('\nEnlaces (pares): total=%d  %s' % (
        len(edges), '  '.join('%s=%d' % (k, v) for k, v in sorted(kinds.items()))))
    for g in group_infra_edges(topo):
        print('  %-8s <-> %-9s %d enlace(s) [%s]%s' % (
            short_dev(g['x']), short_dev(g['y']), len(g['links']),
            'confirmado' if g['confirmed'] else 'um lado',
            ('  ' + g['lag']) if g['lag'] else ''))
    print('\nArquivos gerados em %s/' % outdir)
    for p in sorted(outdir.iterdir()):
        print('  %-22s %8d bytes' % (p.name, p.stat().st_size))
    return 0


if __name__ == '__main__':
    sys.exit(main())
