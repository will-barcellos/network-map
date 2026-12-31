#!/usr/bin/env python3
"""Testes da exportacao v1 do mapa Zabbix 7.0 (rodar: python3 -m unittest discover -s tests)."""
import copy
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import export_zabbix_map as E  # noqa: E402


class ZabbixExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.topo = json.loads(E.DEFAULT_TOPOLOGY.read_text(encoding='utf-8'))
        cls.template = yaml.safe_load(E.DEFAULT_TEMPLATE.read_text(encoding='utf-8'))

    def _build(self, **kwargs):
        return E.build_export(self.topo, self.template, **kwargs)

    def test_default_v1_schema_and_counts(self):
        doc, stats = self._build()
        E.validate_export(doc)
        m = doc['zabbix_export']['maps'][0]
        self.assertEqual(doc['zabbix_export']['version'], '7.0')
        self.assertEqual(m['name'], 'Mapa L2 LLDP JVE')
        self.assertNotEqual(m['name'], 'DC-JVE')
        self.assertEqual((m['width'], m['height']), ('4000', '2400'))
        self.assertEqual(m['shapes'], {})
        self.assertEqual(m['lines'], {})
        self.assertEqual(stats['elements'], 45)
        self.assertEqual(stats['links'], 55)
        self.assertEqual(stats['confirmed_links'], 21)
        self.assertEqual(stats['one_sided_links'], 34)
        self.assertEqual(stats['stale_markers'], 15)
        self.assertEqual(len(doc['zabbix_export']['images']), 1)
        image_names = {i['name'] for i in doc['zabbix_export']['images']}
        self.assertEqual(image_names, {'Switch_48'})
        self.assertTrue(all(s['elementtype'] == '4' for s in m['selements']))
        self.assertTrue(all(s['icon_off']['name'] == 'Switch_48' for s in m['selements']))
        labels = '\n'.join(s['label'] for s in m['selements'])
        self.assertNotIn('{HOSTNAME}', labels)
        self.assertNotIn('{IPADDRESS}', labels)
        for s in m['selements']:
            self.assertEqual(int(s['x']) % 20, 0)
            self.assertEqual(int(s['y']) % 20, 0)
            self.assertEqual((s['width'], s['height']), ('200', '200'))
        self.assertTrue(all(l['drawtype'] == '2' for l in m['links']))
        self.assertTrue(all(l['color'] in ('2E7D32', '00FFFF') for l in m['links']))
        self.assertTrue(all(l['label'] == '' for l in m['links']))

    def test_default_output_is_deterministic_and_cli_writes_valid_yaml(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / 'map.yaml'
            with redirect_stdout(io.StringIO()):
                rc1 = E.main(['--out', str(out), '--quiet'])
            raw1 = out.read_text(encoding='utf-8')
            with redirect_stdout(io.StringIO()):
                rc2 = E.main(['--out', str(out), '--quiet'])
            raw2 = out.read_text(encoding='utf-8')
            self.assertEqual(rc1, 0)
            self.assertEqual(rc2, 0)
            self.assertEqual(raw1, raw2)
            doc = yaml.safe_load(raw1)
            E.validate_export(doc)
            m = doc['zabbix_export']['maps'][0]
            self.assertEqual(len(m['selements']), 45)
            self.assertEqual(len(m['links']), 55)
            self.assertEqual(doc['zabbix_export']['version'], '7.0')
            self.assertTrue(all('y' in s and 'x' in s for s in m['selements']))

    def test_confirmed_only_and_hide_one_sided(self):
        doc, stats = self._build(confirmed_only=True)
        E.validate_export(doc)
        self.assertEqual(stats['elements'], 18)
        self.assertEqual(stats['links'], 21)
        self.assertEqual(stats['confirmed_links'], 21)
        self.assertEqual(stats['one_sided_links'], 0)
        m = doc['zabbix_export']['maps'][0]
        self.assertTrue(all(l['color'] == '2E7D32' for l in m['links']))

        doc2, stats2 = self._build(hide_one_sided=True)
        E.validate_export(doc2)
        self.assertEqual(stats2['elements'], 45)
        self.assertEqual(stats2['links'], 21)
        self.assertEqual(stats2['one_sided_links'], 0)

    def test_exclude_stale(self):
        doc, stats = self._build(exclude_stale=True)
        E.validate_export(doc)
        self.assertEqual(stats['elements'], 30)
        self.assertEqual(stats['links'], 38)
        self.assertEqual(stats['stale_markers'], 0)
        m = doc['zabbix_export']['maps'][0]
        self.assertTrue(all('(?)\n' not in s['label'] and not s['label'].endswith('(?)')
                            for s in m['selements']))

    def test_include_nic_and_include_all(self):
        doc_nic, stats_nic = self._build(include_nic=True)
        E.validate_export(doc_nic)
        self.assertEqual((stats_nic['elements'], stats_nic['links']), (109, 119))
        self.assertEqual((doc_nic['zabbix_export']['maps'][0]['width'],
                          doc_nic['zabbix_export']['maps'][0]['height']), ('8000', '6000'))
        self.assertGreater(stats_nic['stale_markers'], 0)

        doc_all, stats_all = self._build(include_all=True)
        E.validate_export(doc_all)
        m_all = doc_all['zabbix_export']['maps'][0]
        self.assertEqual((stats_all['elements'], stats_all['links']), (173, 185))
        self.assertEqual((m_all['width'], m_all['height']), ('8000', '6000'))
        self.assertTrue(all(s['elementtype'] == '4' for s in m_all['selements']))

    def test_link_ports_labels(self):
        doc, stats = self._build(link_ports=True)
        E.validate_export(doc)
        self.assertEqual((stats['elements'], stats['links']), (45, 55))
        m = doc['zabbix_export']['maps'][0]
        self.assertTrue(any(l['label'] for l in m['links']))

    def test_refuses_overwriting_inputs_and_bad_size(self):
        saved = E.DEFAULT_TOPOLOGY.read_bytes()
        with tempfile.TemporaryDirectory() as td:
            tmpl = Path(td) / 'template.yaml'
            tmpl.write_bytes(E.DEFAULT_TEMPLATE.read_bytes())
            err = io.StringIO()
            with redirect_stderr(err), redirect_stdout(io.StringIO()):
                rc = E.main(['--out', str(E.DEFAULT_TOPOLOGY), '--quiet'])
            self.assertEqual(rc, 1)
            self.assertIn('topology.json', err.getvalue())
            self.assertEqual(E.DEFAULT_TOPOLOGY.read_bytes(), saved)

            out = Path(td) / 'out.yaml'
            err = io.StringIO()
            with redirect_stderr(err), redirect_stdout(io.StringIO()):
                rc = E.main(['--include-all', '--size', '4000x2400',
                             '--out', str(out), '--quiet'])
            self.assertEqual(rc, 1)
            self.assertIn('use --size maior', err.getvalue())
            self.assertFalse(out.exists())

    def test_validate_export_rejects_unsafe_mutations(self):
        doc, _ = self._build()
        bad_name = copy.deepcopy(doc)
        bad_name['zabbix_export']['maps'][0]['name'] = 'DC-JVE'
        with self.assertRaises(ValueError):
            E.validate_export(bad_name)

        bad_label = copy.deepcopy(doc)
        bad_label['zabbix_export']['maps'][0]['selements'][0]['label'] = '{HOSTNAME}'
        with self.assertRaises(ValueError):
            E.validate_export(bad_label)

        bad_link = copy.deepcopy(doc)
        bad_link['zabbix_export']['maps'][0]['links'][0]['selementid1'] = '9999999'
        with self.assertRaises(ValueError):
            E.validate_export(bad_link)

    def test_cli_check_only(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / 'map.yaml'
            with redirect_stdout(io.StringIO()):
                self.assertEqual(E.main(['--out', str(out), '--quiet']), 0)
            capture = io.StringIO()
            with redirect_stdout(capture):
                rc = E.main(['--out', str(out), '--check-only'])
            self.assertEqual(rc, 0)
            self.assertIn('OK:', capture.getvalue())
            bad = Path(td) / 'bad.yaml'
            bad.write_text('foo: bar\n', encoding='utf-8')
            with redirect_stderr(io.StringIO()):
                self.assertEqual(E.main(['--out', str(bad), '--check-only', '--quiet']), 1)


if __name__ == '__main__':
    unittest.main()
