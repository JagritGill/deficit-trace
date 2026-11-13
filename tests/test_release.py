from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from scripts.check_release import check, INVENTORY


class ReleaseTests(unittest.TestCase):
    def test_real_inventory(self):
        self.assertEqual(check(Path('.'))['files'], len(INVENTORY))

    def test_extra_missing_symlink_and_sensitive_pattern(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in INVENTORY:
                dest = root / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(name, dest)
            check(root)
            extra = root / 'extra.txt'
            extra.write_text('extra')
            with self.assertRaises(ValueError):
                check(root)
            extra.unlink()
            license_text = (root / 'LICENSE').read_text()
            (root / 'LICENSE').unlink()
            with self.assertRaises(ValueError):
                check(root)
            (root / 'LICENSE').write_text(license_text)
            (root / 'extra-link').symlink_to(root / 'LICENSE')
            with self.assertRaises(ValueError):
                check(root)
            (root / 'extra-link').unlink()
            (root / 'README.md').write_text('gh' + 'p_' + 'a'*32)
            with self.assertRaises(ValueError):
                check(root)

    def test_readme_output_and_api(self):
        text = Path('README.md').read_text()
        expected = re.search(r'```text\n(.*?)\n```', text, re.S).group(1)
        actual = subprocess.run([sys.executable, '-B', '-m', 'deficit_trace', 'examples/unequal-packets.json'],
                                capture_output=True, text=True, check=True).stdout.rstrip('\n')
        self.assertEqual(actual, expected)
        for block in re.findall(r'```python\n(.*?)\n```', text, re.S):
            exec(compile(block, 'README.md', 'exec'), {})
