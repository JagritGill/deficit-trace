# Working on deficit-trace

This is an offline, finite, synthetic packet scheduler model. It never opens a
socket, invokes traffic control, reads packet captures, or configures hardware.
Preserve existing changes and keep implementation in this repository only.

## Map and invariants

- `deficit_trace/model.py`: strict schema, integer limits and immutable inputs.
- `deficit_trace/scheduler.py`: DRR/packet-RR timeline and credit accounting.
- `deficit_trace/report.py`, `__main__.py`: text and JSON CLI.
- `tests/`: scenario, independent oracle, validation and CLI/release tests.
- `scripts/check_release.py`: explicit public inventory, local links and patterns.
- [Architecture](docs/architecture.md) defines completion-boundary arrivals,
  zero-time visits, empty-queue reset and sweep compression. Do not silently
  change these rules or call this a Linux/kernel emulator.

All packets are serialized at one byte per tick. Equal-time arrivals follow input
order. A currently transmitting flow stays active through packet completion.
Credit granted = bytes served + credit discarded after the full trace drains.
A compressed sweep changes credit and logical visit counts, never clock time or
service order. Use an uncompressed independent oracle for changes to this logic.

## Commands (verification results in README)

No installation or third-party runtime packages are needed. From this folder:

```sh
python3 -B -m unittest discover -s tests -v
python3.13 -B -m unittest discover -s tests -v
python3 -B scripts/check_release.py
python3 -B -m deficit_trace examples/unequal-packets.json
python3 -B -m deficit_trace examples/idle-reset.json --policy drr --format json
python3 -B -m deficit_trace examples/large-packet.json --policy drr
python3 -B -m deficit_trace --help
python3 -m compileall -q deficit_trace tests scripts
```

Expected success is exit 0. Invalid input/CLI arguments exit 2 with no report.
No static type checker is configured; compileall checks syntax, not types.
Run both runtimes when present; do not install tools or change machine settings.

## Safe handoff

Use only synthetic fixtures. Review the exact release inventory, provenance,
license and [related work](docs/related-work.md) before publication. Do not copy
upstream scheduler code. Keep personal paths, tokens and internal coordination
out of release files. Do not add services, telemetry, external reviewers, paid
components or credentials. Publication needs separate authorization and verified
account/remote/CI evidence; a local test pass is not remote CI success.
