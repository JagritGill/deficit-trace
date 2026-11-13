"""Deterministic plain text; machine-readable reports use the same data."""


def render(report):
    if 'drr' in report:
        return (render(report['drr']) + '\n\n' + render(report['rr']) +
                '\n\nWait delta (DRR - RR): ' +
                ', '.join(f"{p['id']}={p['delta']:+d}" for p in report['waiting_comparison']))
    title = 'DRR' if report['policy'] == 'drr' else 'Packet-RR'
    lines = [f"{title}: end={report['end']} busy={report['busy_ticks']} idle={report['idle_ticks']}",
             f"Order: {', '.join(p['id'] for p in report['packets']) or '(empty)'}",
             f"Visits: {report['logical_visits']} logical / {report['ledger_records']} ledger records"]
    for f in report['flows']:
        line = f"{f['flow']}: packets={f['packets']} bytes={f['bytes']} wait_sum={f['wait_sum']} wait_max={f['wait_max']}"
        if report['policy'] == 'drr':
            line += f" credit={f['granted']} granted - {f['discarded']} discarded"
        lines.append(line)
    return '\n'.join(lines)
