# Research, overlap and independent scope

Research date: **2026-11-13**, before the project folder or implementation was
created. Searches included “deficit round robin simulator scheduler github packet
scheduling”, “deficit round robin ns.py”, “deficit round robin Linux tc drr ns3
documentation”, the proposed name “deficit-trace”, and a personal-account
scheduler-name search. This was a bounded public-documentation review, not an
exhaustive search or a guarantee of name availability or worldwide uniqueness.

## Closest observed tools

- [ns.py public repository/README](https://github.com/TL-System/ns.py) describes a
  SimPy-based discrete-event network simulator with DRR, packet generators,
  timing, monitors and composed networks. This is substantial functional overlap.
  `deficit-trace` is a much narrower finite JSON-to-ledger teaching tool with no
  third-party packages, no sockets and an explicit compressed credit record.
  This is a scope/design choice, not a claim that ns.py cannot emit equivalent
  evidence. Its implementation was not examined, copied or translated.
- [ToolsFYI Network Queue Discipline Simulator](https://www.toolsfyi.com/tools/developer-tools/network-queue-discipline-simulator)
  appeared in search with a JSON example containing a DRR policy, byte rate,
  buffer limit, flows/quanta and packet arrivals/sizes. That is close overlap,
  not a novel concept invented here. **Only its indexed excerpt was available;
  opening the full page failed.** Its exact semantics, output and licensing were
  not verified; no feature-absence or superiority claim is made, and no material
  from it is bundled. This project's fixtures were independently constructed.
- [gmichelo/drr public README](https://github.com/gmichelo/drr) documents a Go
  channel scheduler merging live inputs with weighted rates, omitting empty
  flows. It is a live execution library, while this project is an offline packet
  cost/timing explanation. We inspected the README, not its scheduler source.
- [happy-simulator queue-policy documentation](https://adamfilli.github.io/happy-simulator/reference/components/queue-policies/)
  describes reusable queue policies including fair/weighted queues and active
  queue management. This project chooses a small, fixed model rather than a
  composable simulation framework. No package or source from it is used.

## Established concepts and primary references

- M. Shreedhar and George Varghese, [Efficient Fair Queuing Using Deficit Round-Robin](https://web.stanford.edu/class/ee384x/EE384X/papers/DRR.pdf),
  IEEE/ACM Transactions on Networking, June 1996; the inspected abstract credits
  the established DRR algorithm and its application to indivisible service.
  Algorithm invention and its published efficiency claims are not ours. The
  original study's theorem/performance claims are not claims about this program.
- [iproute2's DRR manual at a fixed public revision](https://kernel.googlesource.com/pub/scm/network/iproute2/iproute2/+/6e15d27aae947510efd824c7ce4bc7ea3b8a5aae/man/man8/tc-drr.8)
  describes byte quanta, deficit counters, active classes, whole-packet selection
  and a pure scheduler rather than a shaper. It also cites the original research.
  We read documentation, not kernel source. Our visit-entry grants and
  completion-boundary admission/reset rules are explicitly specified separately;
  we do not claim kernel-equivalent timing or active-list behavior.

## What was independently built

The bounded schema, immutable input records, completion-boundary state machine,
compressed sweep evidence, credit-conservation report, packet-RR comparison,
synthetic examples and independent tick oracle were written from scratch with
AI assistance. The sweep formula follows the simple integer inequality for the
next head fitting after a grant; no upstream source or pseudocode was translated.

The useful angle is inspecting **why** service order and credit change: the
[reset example](../examples/idle-reset.json) proves that idle credit is discarded;
the [boundary example](../examples/completion-boundary.json) fixes same-tick
semantics; the [large-packet example](../examples/large-packet.json) explains one
billion no-time logical visits with two records. These are demonstrated features,
not assertions that competing projects lack them. Prior portfolio scheduler work
analyzes dependency graphs and worker budgets; this tool models byte-credit
queues without task dependencies.

No upstream code, fixtures, images, assets or snippets are bundled. Runtime and
CI dependencies, licenses and the shared release-workflow conventions are listed
in [THIRD_PARTY_NOTICES.md](../THIRD_PARTY_NOTICES.md). No comparator was installed
or benchmarked. Public README/documentation statements can change, and the online
excerpt limitation remains part of this comparison.
