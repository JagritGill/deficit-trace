"""A deliberately explicit completion-boundary DRR model, not a kernel emulator."""
from collections import deque
from .model import parse


def simulate(document, policy='drr'):
    """Return a fresh report after draining a validated finite trace.

    DRR grants credit at visit entry. Packet-RR sends one packet per visit and
    ignores quanta. Neither policy charges simulated time for scheduler work.
    """
    if policy not in ('drr', 'rr'):
        raise ValueError('policy must be drr or rr')
    scenario = parse(document)
    queues = {f.id: deque() for f in scenario.flows}
    quantum = {f.id: f.quantum for f in scenario.flows}
    credit = {f.id: 0 for f in scenario.flows}
    stats = {f.id: {'flow': f.id, 'quantum': f.quantum, 'packets': 0,
                    'bytes': 0, 'visits': 0, 'granted': 0, 'discarded': 0,
                    'wait_sum': 0, 'wait_max': 0}
             for f in scenario.flows}
    active, members = deque(), set()
    ledger, services, idles = [], [], []
    position, now, visits = 0, 0, 0

    def admit():
        nonlocal position
        while position < len(scenario.packets) and scenario.packets[position].arrival <= now:
            packet = scenario.packets[position]
            queues[packet.flow].append(packet)
            if packet.flow not in members:
                # A current transmitter remains a member through completion.
                assert credit[packet.flow] == 0
                members.add(packet.flow)
                active.append(packet.flow)
            position += 1

    while position < len(scenario.packets) or active:
        admit()
        if not active:
            later = scenario.packets[position].arrival
            idles.append({'start': now, 'end': later})
            now = later
            admit()

        if policy == 'drr':
            # Skip only complete active-list sweeps in which no head could fit
            # AFTER its grant. The -1 preserves equality as a service event.
            sweeps = min(max(0, (queues[f][0].size - credit[f] - 1) // quantum[f])
                         for f in active)
            if sweeps:
                evidence = []
                for f in active:
                    grant = sweeps * quantum[f]
                    evidence.append({'flow': f, 'head_size': queues[f][0].size,
                                     'credit_before': credit[f], 'grant': grant,
                                     'credit_after': credit[f] + grant})
                    credit[f] += grant
                    stats[f]['granted'] += grant
                    stats[f]['visits'] += sweeps
                ledger.append({'kind': 'empty_sweeps', 'time': now,
                               'first_visit': visits + 1,
                               'last_visit': visits + sweeps * len(active),
                               'sweeps': sweeps, 'flows': evidence})
                visits += sweeps * len(active)

        f = active[0]
        visits += 1
        stats[f]['visits'] += 1
        entry = {'kind': 'visit', 'number': visits, 'flow': f, 'start': now,
                 'credit_before': credit[f] if policy == 'drr' else None,
                 'grant': quantum[f] if policy == 'drr' else None,
                 'packets': []}
        if policy == 'drr':
            credit[f] += quantum[f]
            stats[f]['granted'] += quantum[f]

        while queues[f] and (policy == 'rr' or queues[f][0].size <= credit[f]):
            p = queues[f].popleft()
            start = now
            now += p.size
            if policy == 'drr':
                credit[f] -= p.size
            service = {'id': p.id, 'flow': f, 'arrival': p.arrival, 'size': p.size,
                       'start': start, 'end': now, 'wait': start - p.arrival,
                       'visit': visits,
                       'credit_after': credit[f] if policy == 'drr' else None}
            services.append(service)
            entry['packets'].append(p.id)
            stats[f]['packets'] += 1
            stats[f]['bytes'] += p.size
            stats[f]['wait_sum'] += start - p.arrival
            stats[f]['wait_max'] = max(stats[f]['wait_max'], start - p.arrival)
            # Arrivals at completion join before the empty/reset decision.
            admit()
            if policy == 'rr':
                break

        entry['end'] = now
        if not queues[f]:
            entry['reason'] = 'empty'
            entry['discarded'] = credit[f] if policy == 'drr' else None
            stats[f]['discarded'] += credit[f]
            credit[f] = 0
            assert active.popleft() == f
            members.remove(f)
        else:
            entry['reason'] = 'insufficient_credit' if policy == 'drr' else 'packet_turn'
            entry['head_size'] = queues[f][0].size
            entry['discarded'] = 0 if policy == 'drr' else None
            active.rotate(-1)
        entry['credit_after'] = credit[f] if policy == 'drr' else None
        ledger.append(entry)

    for f in stats:
        assert credit[f] == 0
        if policy == 'drr':
            assert stats[f]['granted'] == stats[f]['bytes'] + stats[f]['discarded']
        else:
            stats[f]['granted'] = stats[f]['discarded'] = None
    busy = sum(p.size for p in scenario.packets)
    assert now == busy + sum(i['end'] - i['start'] for i in idles)
    return {'policy': policy, 'model': 'completion-boundary-v1',
            'bytes_per_tick': 1, 'end': now, 'busy_ticks': busy,
            'idle_ticks': now - busy, 'logical_visits': visits,
            'ledger_records': len(ledger), 'flows': list(stats.values()),
            'packets': services, 'idle_intervals': idles, 'ledger': ledger}


def compare(document):
    """Compare exact packet waiting ticks; deltas are DRR minus packet-RR."""
    drr, rr = simulate(document, 'drr'), simulate(document, 'rr')
    rr_by_id = {p['id']: p for p in rr['packets']}
    differences = [{'id': p['id'], 'drr_wait': p['wait'],
                    'rr_wait': rr_by_id[p['id']]['wait'],
                    'delta': p['wait'] - rr_by_id[p['id']]['wait']}
                   for p in drr['packets']]
    return {'drr': drr, 'rr': rr, 'waiting_comparison': differences}
