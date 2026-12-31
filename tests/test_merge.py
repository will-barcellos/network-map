#!/usr/bin/env python3
"""Testes do merge nao destrutivo e do last_seen (rodar: python3 -m unittest discover -s tests)."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import parse_lldp as P  # noqa: E402
import build_web  # noqa: E402


def snippet(local, local_port, remote, remote_port, chassis='0011-2233-4455'):
    return (
        '<%s>display lldp neighbor\n'
        '%s has 1 neighbor(s):\n\n'
        'Neighbor index :1\n'
        'Chassis type   :MAC address\n'
        'Chassis ID     :%s\n'
        'Port ID type   :Interface name\n'
        'Port ID        :%s\n'
        'System name    :%s\n'
        'System description :Huawei S5735\n'
        'System capabilities supported :Bridge,Router\n'
        'System capabilities enabled :Bridge\n\n'
    ) % (local, local_port, chassis, remote_port, remote)


class MergeTests(unittest.TestCase):
    def test_fresh_stamps_everything(self):
        topo = P.build_topology(snippet('SW-A', 'GE1/0/1', 'SW-B', 'GE1/0/2'), 'novos.txt')
        merged = P.merge_topologies(None, topo, 'T1')
        self.assertEqual(merged['collected_at'], 'T1')
        self.assertEqual(merged['inputs'][0]['collected_at'], 'T1')
        for d in merged['devices'].values():
            self.assertEqual(d['last_seen'], 'T1')
        for e in merged['edges']:
            self.assertEqual(e['last_seen'], 'T1')

    def test_merge_preserves_old_and_adds_new(self):
        old_topo = P.build_topology(snippet('SW-OLD', 'GE1/0/1', 'SW-B', 'GE1/0/9', chassis='00aa-0000-0001'), 'antigos.txt')
        old = P.merge_topologies(None, old_topo, 'T1')
        old_edge_id = old['edges'][0]['id']

        new_topo = P.build_topology(snippet('SW-A', 'GE1/0/1', 'SW-B', 'GE1/0/2', chassis='00aa-0000-0002'), 'novos.txt')
        merged = P.merge_topologies(old, new_topo, 'T2')

        # entradas: antiga preservada (T1) + nova adicionada (T2)
        by_dev = {i['device']: i for i in merged['inputs']}
        self.assertEqual(set(by_dev), {'SW-OLD', 'SW-A'})
        self.assertEqual(by_dev['SW-OLD']['collected_at'], 'T1')
        self.assertEqual(by_dev['SW-A']['collected_at'], 'T2')

        # dispositivos: nenhum removido; SW-B reobservado recebe T2, SW-OLD mantem T1
        self.assertEqual(merged['devices']['SW-OLD']['last_seen'], 'T1')
        self.assertEqual(merged['devices']['SW-A']['last_seen'], 'T2')
        self.assertEqual(merged['devices']['SW-B']['last_seen'], 'T2')

        # enlaces: antigo preservado com id e last_seen T1; novo recebe id maior e T2
        self.assertEqual(len(merged['edges']), 2)
        old_edge = next(e for e in merged['edges'] if e['a'] == 'SW-OLD' or e['b'] == 'SW-OLD')
        self.assertEqual(old_edge['id'], old_edge_id)
        self.assertEqual(old_edge['last_seen'], 'T1')
        new_edge = next(e for e in merged['edges'] if e['a'] == 'SW-A' or e['b'] == 'SW-A')
        self.assertGreater(new_edge['id'], old_edge_id)
        self.assertEqual(new_edge['last_seen'], 'T2')

        # servidores heuristicos recalculados sobre o conjunto mesclado
        self.assertIn('servers_guess', merged)
        # source acumula os arquivos de entrada
        self.assertEqual(merged['source'], 'antigos.txt + novos.txt')

    def test_merge_keeps_confirmation_from_old_side(self):
        both = snippet('SW-A', 'GE1/0/1', 'SW-B', 'GE1/0/2', chassis='0011-2233-4455') + \
               snippet('SW-B', 'GE1/0/2', 'SW-A', 'GE1/0/1', chassis='0011-2233-4466')
        old = P.merge_topologies(None, P.build_topology(both, 'a.txt'), 'T1')
        self.assertTrue(old['edges'][0]['confirmed'])
        only_a = P.build_topology(snippet('SW-A', 'GE1/0/1', 'SW-B', 'GE1/0/2'), 'b.txt')
        merged = P.merge_topologies(old, only_a, 'T2')
        self.assertTrue(merged['edges'][0]['confirmed'])
        self.assertEqual(merged['edges'][0]['status'], 'bidirecional')
        self.assertEqual(merged['edges'][0]['last_seen'], 'T2')

    def test_duplicate_chunks_same_host_deduped(self):
        s = snippet('SW-A', 'GE1/0/1', 'SW-B', 'GE1/0/2')
        topo = P.build_topology(s + s, 'dup.txt')
        self.assertEqual(len(topo['inputs']), 1)
        self.assertEqual(topo['inputs'][0]['records'], 2)
        self.assertEqual(topo['devices']['SW-A']['local_chunks'], ['huawei-short'])

    def test_parse_all_fails_loud(self):
        with self.assertRaises(ValueError):
            P.build_topology('<FOO>\nbar\n')
        info, records = P.parse_all('<FOO>\nbar\n', allow_empty=True)
        self.assertEqual(records, [])
        self.assertEqual(info[0]['format'], 'unknown')

    def test_main_merge_and_fail_safe(self):
        with tempfile.TemporaryDirectory() as td:
            outdir = Path(td) / 'out'
            outdir.mkdir()
            old_file = Path(td) / 'antigos.txt'
            old_file.write_text(snippet('SW-OLD', 'GE1/0/1', 'SW-B', 'GE1/0/9'), encoding='utf-8')
            new_file = Path(td) / 'novos.txt'
            new_file.write_text(snippet('SW-A', 'GE1/0/1', 'SW-B', 'GE1/0/2'), encoding='utf-8')
            bad_file = Path(td) / 'bad.txt'
            bad_file.write_text('<FOO>\nbar\n', encoding='utf-8')

            # write_all_dot valida a presenca dos dispositivos centrais da fabrica real;
            # na topologia sintetica ele e substituido por no-op.
            with patch('parse_lldp.write_all_dot', lambda *a, **k: None):
                rc = P.main([str(old_file), '--outdir', str(outdir), '--no-render', '--collected-at', 'T1'])
                self.assertEqual(rc, 0)
                rc = P.main([str(new_file), '--outdir', str(outdir), '--no-render', '--collected-at', 'T2'])
                self.assertEqual(rc, 0)
            topo_path = outdir / 'topology.json'
            topo = json.loads(topo_path.read_text(encoding='utf-8'))
            self.assertEqual({i['device'] for i in topo['inputs']}, {'SW-OLD', 'SW-A'})
            self.assertEqual(len(topo['edges']), 2)
            before = topo_path.read_bytes()

            rc = P.main([str(bad_file), '--outdir', str(outdir), '--no-render', '--collected-at', 'T3'])
            self.assertEqual(rc, 1)
            self.assertEqual(topo_path.read_bytes(), before)

            model = build_web.build_model(topo)
            self.assertEqual(model['meta']['collected_at'], 'T2')
            self.assertTrue(all(n.get('last_seen') for n in model['nodes']))
            self.assertTrue(all(e.get('last_seen') for e in model['edges']))


if __name__ == '__main__':
    unittest.main()
