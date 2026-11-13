import copy
import itertools
import json
from pathlib import Path
import unittest

from deficit_trace import compare, simulate


def scenario(quanta=(2, 2), packets=()):
    return {'flows': [{'id': f, 'quantum': q} for f, q in zip(('A', 'B'), quanta)],
            'packets': [{'id': f'p{i}', 'flow': f, 'arrival': a, 'size': s}
                        for i, (f, a, s) in enumerate(packets)]}


def tick_oracle(doc, policy):
    """Small-trace oracle: one tick at a time, no production imports or skipping.

    Arrivals happen before completion handling. A visit is a persistent state
    rather than a loop over packets, and scheduler operations take zero ticks.
    """
    arrival = sorted(enumerate(doc['packets']), key=lambda p: (p[1]['arrival'], p[0]))
    quantum = {f['id']: f['quantum'] for f in doc['flows']}
    queues = {f: [] for f in quantum}
    credit = {f: 0 for f in quantum}
    grants = {f: 0 for f in quantum}
    discarded = {f: 0 for f in quantum}
    per_visits = {f: 0 for f in quantum}
    ring, result = [], []
    now, position, count, finished = 0, 0, 0, 0
    current = None
    running_until = None
    sent_in_visit = False
    while finished < len(arrival):
        while position < len(arrival) and arrival[position][1]['arrival'] == now:
            p = arrival[position][1]
            queues[p['flow']].append(p)
            if p['flow'] not in ring:
                ring.append(p['flow'])
            position += 1
        if running_until is not None:
            if now < running_until:
                now += 1
                continue
            running_until = None
            finished += 1
        if current is not None:
            if not queues[current]:
                discarded[current] += credit[current]
                credit[current] = 0
                ring.remove(current)
                current = None
            elif (policy == 'rr' and sent_in_visit) or (policy == 'drr' and queues[current][0]['size'] > credit[current]):
                ring.append(ring.pop(0))
                current = None
        if finished == len(arrival):
            break
        if not ring:
            now += 1
            continue
        if current is None:
            current = ring[0]
            count += 1
            per_visits[current] += 1
            sent_in_visit = False
            if policy == 'drr':
                credit[current] += quantum[current]
                grants[current] += quantum[current]
        p = queues[current][0]
        if policy == 'drr' and p['size'] > credit[current]:
            # Next zero-time iteration closes this empty visit.
            continue
        queues[current].pop(0)
        if policy == 'drr':
            credit[current] -= p['size']
        running_until = now + p['size']
        sent_in_visit = True
        result.append((p['id'], now, running_until, count,
                       credit[current] if policy == 'drr' else None))
    return result, count, grants, discarded, per_visits


class SchedulerTests(unittest.TestCase):
    def test_packet_fairness_is_not_byte_fairness(self):
        doc = json.loads(Path('examples/unequal-packets.json').read_text())
        result = compare(doc)
        self.assertEqual([p['id'] for p in result['drr']['packets']], ['s1', 's2', 's3', 'l1', 'l2', 'l3'])
        self.assertEqual([p['id'] for p in result['rr']['packets']], ['s1', 'l1', 's2', 'l2', 's3', 'l3'])
        self.assertEqual([p['delta'] for p in result['waiting_comparison']], [0, -3, -6, 2, 1, 0])

    def test_idle_credit_reset_changes_later_order(self):
        result = simulate(json.loads(Path('examples/idle-reset.json').read_text()))
        self.assertEqual([p['id'] for p in result['packets']], ['first', 'peer', 'later'])
        self.assertEqual(result['idle_intervals'], [{'start': 1, 'end': 10}])
        self.assertEqual(result['flows'][0]['granted'], 15)
        self.assertEqual(result['flows'][0]['discarded'], 5)

    def test_completion_boundary_keeps_flow_active(self):
        doc = json.loads(Path('examples/completion-boundary.json').read_text())
        self.assertEqual([p['id'] for p in simulate(doc)['packets']], ['a1', 'a2', 'b1'])
        doc['packets'][2]['arrival'] = 3
        self.assertEqual([p['id'] for p in simulate(doc)['packets']], ['a1', 'b1', 'a2'])

    def test_huge_packet_compresses_billion_visits(self):
        doc = scenario((1, 1), [('A', 0, 1_000_000_000)])
        result = simulate(doc)
        self.assertEqual(result['logical_visits'], 1_000_000_000)
        self.assertEqual(result['ledger_records'], 2)
        self.assertEqual(result['ledger'][0]['sweeps'], 999_999_999)
        self.assertEqual(result['packets'][0]['start'], 0)
        self.assertEqual(result['ledger'][1]['number'], 1_000_000_000)

    def test_sweep_equality_and_ring_order(self):
        result = simulate(scenario((2, 3), [('A', 0, 6), ('B', 0, 6)]))
        self.assertEqual(result['ledger'][0]['sweeps'], 1)
        self.assertEqual([p['id'] for p in result['packets']], ['p1', 'p0'])
        self.assertEqual([p['visit'] for p in result['packets']], [4, 5])

    def test_equal_time_uses_packet_input_not_flow_order(self):
        result = simulate(scenario((1, 1), [('B', 0, 1), ('A', 0, 1)]))
        self.assertEqual(result['packets'][0]['flow'], 'B')

    def test_unsorted_input_and_fifo(self):
        result = simulate(scenario((10, 1), [('A', 5, 1), ('A', 0, 2), ('B', 0, 1), ('A', 1, 2)]))
        self.assertEqual([p['id'] for p in result['packets']], ['p1', 'p3', 'p2', 'p0'])

    def test_empty_and_future_only(self):
        for policy in ('drr', 'rr'):
            result = simulate(scenario(), policy)
            self.assertEqual((result['end'], result['logical_visits'], result['packets']), (0, 0, []))
            result = simulate(scenario(packets=[('B', 10**12, 1)]), policy)
            self.assertEqual(result['idle_ticks'], 10**12)
            self.assertEqual(result['end'], 10**12 + 1)

    def test_input_not_mutated_and_outputs_independent(self):
        doc = scenario(packets=[('A', 0, 3), ('B', 2, 1)])
        before = copy.deepcopy(doc)
        first = simulate(doc)
        first['flows'][0]['bytes'] = -1
        self.assertEqual(doc, before)
        self.assertEqual(simulate(doc)['flows'][0]['bytes'], 3)
        with self.assertRaises(ValueError):
            simulate(doc, 'fifo')

    def test_exhaustive_tick_oracle(self):
        count = 0
        for quanta in itertools.product((1, 2, 3), repeat=2):
            for owners in itertools.product(('A', 'B'), repeat=3):
                for sizes in itertools.product((1, 3), repeat=3):
                    for arrivals in itertools.product((0, 1, 3), repeat=3):
                        doc = scenario(quanta, list(zip(owners, arrivals, sizes)))
                        for policy in ('drr', 'rr'):
                            expected, visits, grants, dropped, by_flow = tick_oracle(doc, policy)
                            actual = simulate(doc, policy)
                            observed = [(p['id'], p['start'], p['end'], p['visit'], p['credit_after']) for p in actual['packets']]
                            self.assertEqual(observed, expected, (doc, policy))
                            self.assertEqual(actual['logical_visits'], visits)
                            self.assertEqual(actual['end'], actual['busy_ticks'] + actual['idle_ticks'])
                            self.assertTrue(all(p['wait'] >= 0 for p in actual['packets']))
                            for f in actual['flows']:
                                self.assertEqual(f['visits'], by_flow[f['flow']])
                                if policy == 'drr':
                                    self.assertEqual(f['granted'], grants[f['flow']])
                                    self.assertEqual(f['discarded'], dropped[f['flow']])
                                    self.assertEqual(f['granted'], f['bytes'] + f['discarded'])
                            count += 1
        self.assertEqual(count, 31104)
