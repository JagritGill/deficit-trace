# Model, evidence and tradeoffs

## Exact semantic contract

This model is named `completion-boundary-v1` in output. It is a deliberate
pedagogical variant, not a compatibility promise for any kernel or simulator.

1. Sort finite input by `(arrival tick, input position)`. Newly active flows
   append to an active list in that order, with zero credit. Each flow has a FIFO.
2. When idle, advance directly to the next arrival and admit all arrivals at that
   tick. Report the idle interval, including an initial idle interval from zero.
3. At a DRR visit, grant the selected head flow its quantum. Send whole packets
   while each head packet fits in remaining credit. Packet-RR instead sends one
   packet per visit and ignores quanta.
4. A send is nonpreemptive and takes exactly `size` ticks. The transmitting flow
   remains active, even if it has no additional queued packet during the send.
   Before deciding whether to continue, admit all arrivals through completion,
   sorted by their actual arrival/order. This includes arrivals at completion.
5. If its queue is now empty, remove the flow and discard remaining credit.
   Otherwise DRR rotates the flow when the next head does not fit; RR rotates
   after one packet. Credit carries only while continuously active.
6. Visits, admission and credit grants consume zero simulated time. No future
   arrival can occur while doing only zero-time scheduler operations. Drain all
   input; there is no partial horizon, drop policy or packet cancellation.

A flow may therefore retain credit through the serialization of its last queued
packet if another packet arrives by completion. Reset-at-dequeue implementations
can produce a different result. The boundary example and regression test make
this choice explicit. Do not use output as evidence of Linux behavior.

## Full no-service sweep compression

At a visit boundary, let a flow's head size be `s`, existing credit `d` and quantum
`q`. Exactly `max(0, floor((s-d-1)/q))` further grants can happen without the head
fitting. The minimum across the ordered active list is the number of **complete**
sweeps safe to compress. During them no packet departs, no time passes, and no
future packet arrives. Consequently neither the FIFO heads nor active order can
change. Add `sweeps*q` per flow and advance logical visit counts by
`sweeps * active_count`. Then perform the next actual visit normally.

The minus one matters: equality permits service. Compressing partial sweeps or
rounding upward could reverse service order. Evidence includes per-flow credit
before/after, grant, head size, and the first/last logical visit numbers. A billion
logical visits need only one compressed record and one service visit in the
large-packet example. This saves model work, not real device work.

## Architecture

- [Model](../deficit_trace/model.py): no I/O, validates the complete document and
  creates frozen `Flow`, `Packet` and `Scenario` records. Strict JSON decoding
  rejects duplicate keys; Python callers receive the same semantic validation.
- [Scheduler](../deficit_trace/scheduler.py): per-flow FIFO queues, ordered active
  list and membership set; local counters and a forward-only arrival cursor.
  Produces fresh evidence without mutating its inputs or performing I/O.
- [Reports](../deficit_trace/report.py): compact deterministic text; JSON exposes
  exact report data. The [CLI](../deficit_trace/__main__.py) does one bounded
  read of a regular file and writes only stdout/stderr.
- [Tests](../tests/test_scheduler.py): independent uncompressed tick-state oracle,
  regressions and conservation checks. The oracle does not reuse the engine's
  admission, credit, queue or compression functions.

With P packets and F flows, there are O(PF) noncompressed visits: after a compressed
batch, a packet must be served within F visits. Each compression candidate scans
at most F heads, so this straightforward implementation is O(PF^2 + P log P),
with O(PF) evidence space. Fixed F <= 32 and P <= 1,000 bound the trace. Integer
arithmetic avoids floating-point drift. The byte/time bounds keep arithmetic
small, but output is not intended as a hostile-input service or a large-trace
profiler. Intermediate report dictionaries can be larger than input.

## Deliberate omissions and honest interpretation

No buffer capacity, classification, drop policy, link-rate conversion, packet
headers, retransmission, scheduling overhead, hierarchy, traffic shaping, CPU
preemption, network I/O, stochastic generators or production throughput claims.
No fair-share or latency-bound theorem is asserted for the supplied trace. Finite
workload arrival/order and packet size affect waiting time. Serving all submitted
bytes makes final byte totals equal across policies regardless of scheduling.

The reports explain this model's decisions, not the counterfactual state of a
real network. Use a production network simulator or kernel measurement tool for
that purpose. [Related work](related-work.md) gives appropriate alternatives.
