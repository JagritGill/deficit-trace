"""Strict, bounded synthetic scenarios; no third-party input is executed."""
from dataclasses import dataclass
import json
import re

MAX_FLOWS = 32
MAX_PACKETS = 1000
MAX_VALUE = 1_000_000_000
MAX_ARRIVAL = 1_000_000_000_000
MAX_INPUT_BYTES = 1_048_576
IDENTIFIER = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,31}\Z')


@dataclass(frozen=True)
class Flow:
    id: str
    quantum: int


@dataclass(frozen=True)
class Packet:
    id: str
    flow: str
    arrival: int
    size: int
    index: int


@dataclass(frozen=True)
class Scenario:
    flows: tuple[Flow, ...]
    packets: tuple[Packet, ...]


def _object(value, keys, label):
    if type(value) is not dict or set(value) != set(keys):
        raise ValueError(f'{label} must contain exactly: {", ".join(keys)}')


def _identifier(value, label):
    if type(value) is not str or not IDENTIFIER.fullmatch(value):
        raise ValueError(f'{label} must be a 1-32 character ASCII identifier')
    return value


def _integer(value, lower, upper, label):
    if type(value) is not int or not lower <= value <= upper:
        raise ValueError(f'{label} must be an integer in [{lower}, {upper}]')
    return value


def parse(document):
    """Validate and copy all caller input, including Python API inputs."""
    _object(document, ('flows', 'packets'), 'scenario')
    fs, ps = document['flows'], document['packets']
    if type(fs) is not list or not 1 <= len(fs) <= MAX_FLOWS:
        raise ValueError(f'flows must be a list of 1-{MAX_FLOWS} entries')
    if type(ps) is not list or len(ps) > MAX_PACKETS:
        raise ValueError(f'packets must be a list of at most {MAX_PACKETS} entries')
    flows, flow_ids = [], set()
    for f in fs:
        _object(f, ('id', 'quantum'), 'flow')
        name = _identifier(f['id'], 'flow id')
        if name in flow_ids:
            raise ValueError('duplicate flow id')
        flow_ids.add(name)
        flows.append(Flow(name, _integer(f['quantum'], 1, MAX_VALUE, 'quantum')))
    packets, packet_ids = [], set()
    for index, p in enumerate(ps):
        _object(p, ('id', 'flow', 'arrival', 'size'), 'packet')
        name = _identifier(p['id'], 'packet id')
        flow = _identifier(p['flow'], 'packet flow')
        if name in packet_ids:
            raise ValueError('duplicate packet id')
        if flow not in flow_ids:
            raise ValueError('packet refers to an unknown flow')
        packet_ids.add(name)
        packets.append(Packet(name, flow,
                              _integer(p['arrival'], 0, MAX_ARRIVAL, 'arrival'),
                              _integer(p['size'], 1, MAX_VALUE, 'size'), index))
    return Scenario(tuple(flows), tuple(sorted(packets, key=lambda p: (p.arrival, p.index))))


def load_json(data):
    """Decode bounded UTF-8 JSON, rejecting duplicate keys and nonfinite values."""
    if type(data) is not bytes or len(data) > MAX_INPUT_BYTES:
        raise ValueError(f'input must be at most {MAX_INPUT_BYTES} bytes')

    def pairs(items):
        result = {}
        for k, v in items:
            if k in result:
                raise ValueError('duplicate JSON key')
            result[k] = v
        return result

    def constant(_):
        raise ValueError('nonfinite JSON values are not supported')

    try:
        result = json.loads(data.decode('utf-8'), object_pairs_hook=pairs,
                            parse_constant=constant)
        parse(result)
        return result
    except (UnicodeError, RecursionError) as error:
        raise ValueError('input must be shallow UTF-8 JSON') from error
