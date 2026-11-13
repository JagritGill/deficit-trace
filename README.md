# deficit-trace

Explain where a finite packet scheduler's byte credit went. `deficit-trace` is a
small offline Python model comparing **deficit round robin (DRR)** with
**one-packet round robin** on the same synthetic arrival trace.

A packet-turn scheduler gives a 1-byte packet and a 3-byte packet one turn each.
A byte-credit scheduler can send three 1-byte packets in a visit. This tool makes
that difference inspectable through packet timing, per-visit credit evidence,
empty-queue resets and exact waiting-time deltas. It also compresses full
no-service sweeps, so a billion-byte packet with quantum 1 does not need a
billion loop iterations or ledger entries.

This is an educational model, not a new scheduling algorithm or a Linux qdisc
emulator. It does not send packets, open sockets, read captures, measure a live
network, configure interfaces, or execute supplied code. Similar tools exist;
see [related work and research limits](docs/related-work.md).

## Run

Use Python 3.13+ from this folder. No installation or third-party packages are
needed. The CLI's bounded regular-file reader targets macOS/Linux (POSIX).

```sh
python3 -B -m deficit_trace examples/unequal-packets.json
```

```text
DRR: end=12 busy=12 idle=0
Order: s1, s2, s3, l1, l2, l3
Visits: 4 logical / 4 ledger records
small: packets=3 bytes=3 wait_sum=3 wait_max=2 credit=3 granted - 0 discarded
large: packets=3 bytes=9 wait_sum=18 wait_max=9 credit=9 granted - 0 discarded

Packet-RR: end=12 busy=12 idle=0
Order: s1, l1, s2, l2, s3, l3
Visits: 6 logical / 6 ledger records
small: packets=3 bytes=3 wait_sum=12 wait_max=8
large: packets=3 bytes=9 wait_sum=15 wait_max=9

Wait delta (DRR - RR): s1=+0, s2=-3, s3=-6, l1=+2, l2=+1, l3=+0
```

Here DRR helps the small packets but delays the first two large packets. A finite
trace's waiting times are **not** a proof of long-run fairness or latency bounds.
Both policies eventually drain identical bytes, so final byte totals alone do
not establish fairness either. Quanta are byte grants, not reserved bandwidth.

```sh
python3 -B -m deficit_trace examples/idle-reset.json --policy drr --format json
python3 -B -m deficit_trace examples/completion-boundary.json --policy both
python3 -B -m deficit_trace examples/large-packet.json --policy drr
python3 -B -m deficit_trace --help
```

- [Idle reset](examples/idle-reset.json): unused credit is discarded, so a later
  9-byte packet needs another visit and its peer gets served first.
- [Completion boundary](examples/completion-boundary.json): an arrival exactly
  when the current packet finishes can use that visit's remaining credit. An
  arrival one tick later cannot keep that visit alive.
- [Large packet](examples/large-packet.json): one billion logical visits become
  two ledger records at zero scheduler time. This is an arithmetic model, not
  a prediction that a real scheduler can do a billion visits instantly.

## Input and output

The top-level object has exactly `flows` and `packets`. A flow has exactly `id`
and `quantum`; a packet has exactly `id`, `flow`, `arrival` and `size`.

```json
{
  "flows": [{"id": "A", "quantum": 2}],
  "packets": [{"id": "p1", "flow": "A", "arrival": 0, "size": 3}]
}
```

Units are bytes and ticks; serialization is fixed at **one byte per tick**.
Arrivals are nonnegative integers at most 10^12. Sizes and quanta are positive
integers at most 10^9. There must be 1–32 flows and 0–1,000 packets. Identifiers
are unique within each kind, 1–32 ASCII characters, beginning with a letter or
digit and continuing with letters, digits, underscores, periods or hyphens.
Input packet order breaks equal-arrival ties; flow declaration order does not.
Unsorted arrivals are accepted and sorted stably. Per-flow order is FIFO.

Unknown fields, unknown flows, booleans as numbers, floats, duplicate JSON keys,
nonfinite values and oversized input are rejected. The CLI reads at most 1 MiB
plus one sentinel byte, requires a regular file, and emits no report on errors.
It follows file symlinks to a regular file; it is not a filesystem sandbox. Only
use synthetic traces appropriate for your output destination. Exit codes are
0 for a complete report and 2 for invalid input/arguments or unreadable files.

JSON output includes packet start/end/wait ticks; flow byte, wait and credit
totals; idle intervals; and the full `ledger`. Each visit records the credit
before/after, grant, packets served and why it ended. `empty_sweeps` records the
active order, exact grant per flow and inclusive logical-visit range. It is
lossless for credit/service/count reconstruction, but does not list each empty
visit separately. DRR accounting after drain is `granted = bytes + discarded`.
Packet-RR uses null credit fields. `both` adds waiting comparisons in DRR service
order, with `delta = DRR wait - RR wait`.

## Python API

```python
from deficit_trace import compare, simulate

scenario = {
    "flows": [{"id": "A", "quantum": 2}],
    "packets": [{"id": "p1", "flow": "A", "arrival": 0, "size": 3}],
}
report = simulate(scenario, "drr")
assert report["flows"][0]["granted"] == 4
assert report["flows"][0]["discarded"] == 1
assert compare(scenario)["waiting_comparison"][0]["delta"] == 0
```

Every call validates and copies the input into immutable records. Returned data
is fresh and JSON-compatible; caller input is not mutated. The JSON byte limit
applies to the CLI/decoder, while API values obey the same schema/count bounds.

## Verify and develop

```sh
python3 -B -m unittest discover -s tests -v
python3.13 -B -m unittest discover -s tests -v
python3 -B scripts/check_release.py
python3 -m compileall -q deficit_trace tests scripts
```

Tests include an independent tick-by-tick oracle across 15,552 small traces,
evaluated under both policies (31,104 comparisons), plus large-credit, boundary,
reset, malformed-input and CLI checks. Checked-in CI runs the suite, examples,
syntax and release checks on Python 3.13 and 3.15. Remote CI has not been run.
No static type checker is configured; compilation is a syntax check, not type
checking. See [AGENTS.md](AGENTS.md) for safe maintenance commands and invariants.

[Architecture and tradeoffs](docs/architecture.md) explains the explicit model,
complexity, sweep proof and limits. [Attribution](THIRD_PARTY_NOTICES.md) identifies
runtime and CI dependencies. Original implementation, tests, synthetic examples
and writing were created with AI assistance and are [MIT licensed](LICENSE).
