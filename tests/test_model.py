import copy
import unittest
from deficit_trace import simulate
from deficit_trace.model import MAX_INPUT_BYTES, load_json, parse

BASE = {'flows': [{'id': 'A', 'quantum': 1}],
        'packets': [{'id': 'p', 'flow': 'A', 'arrival': 0, 'size': 1}]}


class ModelTests(unittest.TestCase):
    def test_schema_and_duplicates(self):
        cases = [None, {}, [], {**BASE, 'unexpected': 1}, {**BASE, 'flows': []},
                 {**BASE, 'packets': None}, {**BASE, 'flows': BASE['flows'] * 2},
                 {**BASE, 'packets': BASE['packets'] * 2}]
        for bad in cases:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                simulate(bad)
        for where in ('flows', 'packets'):
            doc = copy.deepcopy(BASE)
            doc[where][0]['extra'] = 1
            with self.assertRaises(ValueError):
                simulate(doc)

    def test_integers_are_strict_and_bounded(self):
        for section, key, upper, lower in [('flows', 'quantum', 10**9, 1), ('packets', 'size', 10**9, 1), ('packets', 'arrival', 10**12, 0)]:
            for value in [True, False, '1', 1.0, None, lower - 1, upper + 1, float('nan')]:
                doc = copy.deepcopy(BASE)
                doc[section][0][key] = value
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    parse(doc)
            for value in (lower, upper):
                doc = copy.deepcopy(BASE)
                doc[section][0][key] = value
                parse(doc)

    def test_identifier_unknown_flow_and_counts(self):
        for bad in ('', 'a'*33, 'snow☃', '\x1b[31m', 'a\nb', 'a/b', [], True):
            doc = copy.deepcopy(BASE)
            doc['flows'][0]['id'] = bad
            with self.assertRaises(ValueError):
                parse(doc)
        doc = copy.deepcopy(BASE)
        doc['packets'][0]['flow'] = 'missing'
        with self.assertRaises(ValueError):
            parse(doc)
        with self.assertRaises(ValueError):
            parse({**BASE, 'flows': [{'id': f'f{i}', 'quantum': 1} for i in range(33)]})
        with self.assertRaises(ValueError):
            parse({**BASE, 'packets': [BASE['packets'][0]] * 1001})

    def test_json_rejects_duplicate_keys_nonfinite_deep_and_encoding(self):
        for data in (b'{"flows":[],"flows":[],"packets":[]}', b'{"x":NaN}', b'{"x":Infinity}', b'\xff', b'{}', b'['*2000+b']'*2000, b' '* (MAX_INPUT_BYTES + 1)):
            with self.subTest(data=data[:25]), self.assertRaises(ValueError):
                load_json(data)
        self.assertEqual(load_json(b'{"flows":[{"id":"A","quantum":1}],"packets":[]}')['packets'], [])
