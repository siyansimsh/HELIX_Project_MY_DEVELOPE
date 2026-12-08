"""Host contract using native-format usage records and the two sides of a lease ACK."""
from pathlib import Path
import tempfile
import time

from base import v23
from controller import atomic_json, load
from role_budget import RoleBudget


def test_budget(tmp_path):
    root = tmp_path
    limits = v23.limits(2, 2, 16, 36, 2)
    deadline = time.monotonic_ns()+60_000_000_000
    lease = dict(number=0, deadline_ns=deadline, authorized_seconds=2)
    atomic_json(root/'LEASE.json', lease)
    budget = RoleBudget(root, limits)

    def usage(senses, comms, grids, native_limits=limits):
        atomic_json(root/'USAGE.json', dict(limits=native_limits, deadline_ns=deadline, terminal='false',
                    used=dict(sensing_bursts=senses, communication_tbs=comms, total_grids=grids)))
        return budget.read()

    budget.issued['SENSE'] = 2
    state = usage(1, 0, 16)
    assert budget.reason(state,'SENSE') == 'SENSE_QUOTA_EXHAUSTED'
    assert budget.native_wait(state,2,'SENSE') is None  # last legal slot submitted but not yet charged
    state = usage(2, 0, 32)
    assert budget.native_wait(state,2,'SENSE') is None  # charged; final receipt may still be in flight
    reason = budget.native_wait(state,3,'SENSE')
    assert reason == 'SENSE_QUOTA_EXHAUSTED' and budget.reason(state,'COMM',2) is None
    for _ in range(2):
        budget.note('native_wait_SENSE',reason,state,3)
    note = load(root/'ROLE_SCHEDULER.jsonl')
    assert (note['index'],note['reason'],note['remaining_comm']) == (3,reason,2)
    assert budget.reason(state,'COMM',1,protected_tbs=2) == 'COMM_CAPACITY_COMMITTED'
    state = usage(1, 0, 16, dict(limits,total_grids=17))
    assert budget.native_wait(state,2,'COMM') == 'GRID_QUOTA_UNAVAILABLE'
    state = usage(2, 2, 36)
    assert [budget.reason(state,r) for r in ('SENSE','COMM')] == ['SENSE_QUOTA_EXHAUSTED','COMM_QUOTA_EXHAUSTED']
    # A proposal or even an early native projection cannot release the Host budget.
    atomic_json(root/'LEASE.json',dict(lease,state='WAIT_NATIVE_ACK'))
    usage_path = root/'USAGE.json'
    prior = load(usage_path)
    newer = dict(prior, deadline_ns=deadline+2_000_000_000,
                 limits=dict(limits, sensing_bursts=4, communication_tbs=4, total_grids=72))
    atomic_json(usage_path,newer)
    assert budget.reason(budget.read(),'COMM') == 'COMM_QUOTA_EXHAUSTED'
    atomic_json(usage_path,prior)  # native has acknowledged, but has not charged another job yet
    atomic_json(root/'LEASE.json',dict(number=1,deadline_ns=deadline+2_000_000_000,authorized_seconds=4))
    state = budget.read()
    assert (state['SENSE'],state['COMM'],state['grids']) == (2,2,36)
    assert budget.reason(state,'COMM',count=2) is None
    assert budget.reason(state,'SENSE',protected_tbs=2) is None
    assert budget.reason(dict(state,grids=16),'SENSE',protected_tbs=1) == 'GRID_QUOTA_UNAVAILABLE'
    assert budget.reason(dict(state,deadline=time.monotonic_ns()),'COMM') == 'SESSION_DEADLINE'
    atomic_json(root/'STOP_REQUEST.json',dict(reason='test'))
    assert all(budget.reason(budget.read(),r) == 'SESSION_STOPPED' for r in ('SENSE','COMM'))


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as directory:
        test_budget(Path(directory))
    print('PASS role quotas, pending reservations, grid protection, native wait, renewal, deadline and STOP')
