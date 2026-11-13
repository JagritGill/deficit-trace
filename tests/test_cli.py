import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class CLITests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, '-B', '-m', 'deficit_trace', *args],
                              capture_output=True, text=True, timeout=10)

    def test_all_examples_formats_policies(self):
        for path in sorted(Path('examples').glob('*.json')):
            for policy in ('drr', 'rr', 'both'):
                for fmt in ('text', 'json'):
                    result = self.run_cli(str(path), '--policy', policy, '--format', fmt)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stderr, '')
                    if fmt == 'json':
                        value = json.loads(result.stdout)
                        self.assertIn('drr' if policy == 'both' else 'policy', value)
                    else:
                        self.assertIn('Order:', result.stdout)

    def test_errors_no_report_and_no_raw_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'private-marker.json'
            for content in ('{}', '{"flows":', '{"flows":[{"id":"A","quantum":true}],"packets":[]}', ' '*1048577):
                path.write_text(content)
                result = self.run_cli(str(path))
                self.assertEqual((result.returncode, result.stdout), (2, ''))
                self.assertNotIn('private-marker', result.stderr)
            result = self.run_cli(str(path) + '.missing')
            self.assertEqual((result.returncode, result.stdout), (2, ''))
            self.assertNotIn('private-marker', result.stderr)
            if hasattr(os, 'mkfifo'):
                fifo = Path(temp) / 'fifo'
                os.mkfifo(fifo)
                result = self.run_cli(str(fifo))
                self.assertEqual((result.returncode, result.stdout), (2, ''))

    def test_help_and_bad_options(self):
        self.assertEqual(self.run_cli('--help').returncode, 0)
        self.assertEqual(self.run_cli('examples/idle-reset.json', '--policy', 'fifo').returncode, 2)
