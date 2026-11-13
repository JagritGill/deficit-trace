"""Read one bounded local regular file and write a report to stdout."""
import argparse
import json
import os
import stat
import sys
from .model import MAX_INPUT_BYTES, load_json
from .report import render
from .scheduler import compare, simulate


def main(argv=None):
    parser = argparse.ArgumentParser(description='Offline DRR and packet-RR credit/timing ledger.')
    parser.add_argument('scenario', help='synthetic scenario JSON file')
    parser.add_argument('--policy', choices=('drr', 'rr', 'both'), default='both')
    parser.add_argument('--format', choices=('text', 'json'), default='text')
    args = parser.parse_args(argv)
    try:
        # Nonblocking open rejects FIFOs without hanging. No write access.
        fd = os.open(args.scenario, os.O_RDONLY | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as source:
            if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
                raise ValueError('scenario must be a regular file')
            data = source.read(MAX_INPUT_BYTES + 1)
        document = load_json(data)
        report = compare(document) if args.policy == 'both' else simulate(document, args.policy)
        print(json.dumps(report, indent=2, sort_keys=True) if args.format == 'json' else render(report))
        return 0
    except (OSError, ValueError, RecursionError):
        # Do not echo arbitrary supplied file paths or JSON into terminals/logs.
        print('deficit-trace: invalid or unreadable scenario; check the documented schema and bounds', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
