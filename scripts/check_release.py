"""Local release scope/pattern checks; not a proof of privacy or security."""
import ast
import json
from pathlib import Path
import re
import sys

INVENTORY = frozenset({
    '.github/workflows/ci.yml', '.gitignore', 'AGENTS.md', 'LICENSE', 'README.md',
    'THIRD_PARTY_NOTICES.md', 'docs/architecture.md', 'docs/related-work.md',
    'examples/unequal-packets.json', 'examples/idle-reset.json',
    'examples/large-packet.json', 'examples/completion-boundary.json',
    'deficit_trace/__init__.py', 'deficit_trace/__main__.py',
    'deficit_trace/model.py', 'deficit_trace/scheduler.py', 'deficit_trace/report.py',
    'scripts/check_release.py', 'tests/test_cli.py', 'tests/test_model.py',
    'tests/test_scheduler.py', 'tests/test_release.py',
})
PATTERNS = [
    re.compile(r'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----'),
    re.compile(r'\bgh[pousr]_[A-Za-z0-9]{20,}\b'),
    re.compile(r'\bgithub_pat_[A-Za-z0-9_]{30,}\b'),
    re.compile(r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b'),
    re.compile(r'\bxox[baprs]-[A-Za-z0-9-]{20,}\b'),
    re.compile(r'/(?:Users|home)/[^\s/]+/'),
]
IMPORTS = {'argparse', 'collections', 'dataclasses', 'json', 'os', 're', 'stat', 'sys'}


def check(root):
    root = Path(root).resolve()
    actual = set()

    def walk(directory):
        for path in directory.iterdir():
            if path.is_symlink():
                raise ValueError('symlink outside release scope')
            if path.name == '__pycache__' or (directory == root and path.name in ('.git', 'out', '.DS_Store')):
                continue
            if path.is_dir():
                walk(path)
            elif path.is_file():
                actual.add(path.relative_to(root).as_posix())
            else:
                raise ValueError('non-regular release entry')
    walk(root)
    if actual != INVENTORY:
        raise ValueError('release inventory mismatch; review added/missing files')
    links = 0
    for name in sorted(INVENTORY):
        content = (root / name).read_text(encoding='utf-8')
        if '\0' in content or any(p.search(content) for p in PATTERNS):
            raise ValueError(f'binary or credential/private-path pattern in {name}; inspect locally')
        if name.endswith('.md'):
            for target in re.findall(r'\[[^\]]+\]\(([^)\s]+)\)', content):
                if target.startswith(('https://', 'http://', '#')):
                    continue
                destination = (root / name).parent / target.split('#')[0]
                try:
                    local = destination.resolve().relative_to(root).as_posix()
                except ValueError:
                    raise ValueError(f'out-of-scope local link in {name}') from None
                if local not in INVENTORY:
                    raise ValueError(f'unlisted local link in {name}')
                links += 1
        if name.endswith('.py'):
            tree = ast.parse(content, filename=name)
            if name.startswith('deficit_trace/'):
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        modules = [a.name.split('.')[0] for a in node.names]
                    elif isinstance(node, ast.ImportFrom) and not node.level:
                        modules = [(node.module or '').split('.')[0]]
                    else:
                        continue
                    if any(m not in IMPORTS for m in modules):
                        raise ValueError(f'unreviewed runtime import in {name}')
        if name.endswith('.json'):
            json.loads(content)
    if 'MIT License' not in (root / 'LICENSE').read_text():
        raise ValueError('missing MIT license')
    return {'files': len(INVENTORY), 'local_links': links}


if __name__ == '__main__':
    try:
        print(json.dumps(check(Path(__file__).resolve().parents[1])))
    except (OSError, ValueError, SyntaxError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
