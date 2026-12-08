"""Host admission against the current acknowledged lease and native reservation counts."""
import json
import time

from helix_isac.storage import load


class RoleBudget:
    def __init__(self, root, limits):
        self.root = root
        self.initial = limits
        self.issued = {'SENSE': 0, 'COMM': 0}
        self.copies = {'SENSE': limits['sensing_copies'], 'COMM': limits['communication_copies']}
        self.encoding_tbs = 0
        self.last_note = {}

    def read(self):
        # LEASE grows only after Lease validates native accepted_N.json. USAGE can
        # still contain pre-renewal limits until native charges its next job.
        lease = load(self.root/'LEASE.json')
        usage_path = self.root/'USAGE.json'
        usage = load(usage_path) if usage_path.exists() else {}
        used = usage.get('used', {})
        extra = lease['authorized_seconds'] - self.initial['seconds']
        counts = dict(SENSE=int(used.get('sensing_bursts', 0)), COMM=int(used.get('communication_tbs', 0)))
        limits = dict(SENSE=self.initial['sensing_bursts']+extra, COMM=self.initial['communication_tbs']+extra,
                      grids=self.initial['total_grids']+extra*sum(self.copies.values()))
        # Native may already record the next grant before Host has validated it.
        # Use the narrower bounds until both sides agree on the grant.
        projected = usage.get('limits', {})
        if int(usage.get('deadline_ns', 0)) >= lease['deadline_ns']:
            for name, field in [('SENSE','sensing_bursts'), ('COMM','communication_tbs'), ('grids','total_grids')]:
                limits[name] = min(limits[name], int(projected[field]))
        charged = {r: max(self.issued[r], counts[r]) for r in counts}
        grids = max(int(used.get('total_grids', 0)), sum(charged[r]*self.copies[r] for r in charged))
        ended = (str(usage.get('terminal', '')).lower() == 'true' or
                 any((self.root/name).exists() for name in ('STOP_REQUEST.json','END.json','p3_run/P3_SESSION_RECEIPT.json')))
        return dict(SENSE=limits['SENSE']-charged['SENSE'], COMM=limits['COMM']-charged['COMM'],
                    grids=limits['grids']-grids, limits=limits,
                    deadline=lease['deadline_ns'], ended=ended, native=counts,
                    native_grids=int(used.get('total_grids', 0)), grant=lease['number'])

    def reason(self, state, role, count=1, protected_tbs=0):
        if state['ended']:
            return 'SESSION_STOPPED'
        copies = self.copies[role]*count
        if state['deadline'] - time.monotonic_ns() <= copies*123776*10**9//245760000:
            return 'SESSION_DEADLINE'
        if state[role] < count:
            return role+'_QUOTA_EXHAUSTED'
        if role == 'COMM' and state[role]-protected_tbs < count:
            return 'COMM_CAPACITY_COMMITTED'
        if state['grids'] - protected_tbs*self.copies['COMM'] < copies:
            return 'GRID_QUOTA_UNAVAILABLE'
        return None

    def native_wait(self, state, index, role):
        # Once native charges this ordinal, an absent receipt is ordinary capture
        # latency, even when this reservation consumed the last available slot.
        if sum(state['native'].values()) >= index:
            return None
        before = dict(state)
        before[role] = state['limits'][role] - state['native'][role]
        before['grids'] = state['limits']['grids'] - state['native_grids']
        return self.reason(before, role)

    def note(self, phase, reason, state, index=None):
        key = (reason, state['grant'], index)
        if self.last_note.get(phase) == key:
            return
        self.last_note[phase] = key
        with (self.root/'ROLE_SCHEDULER.jsonl').open('a') as log:
            row = dict(monotonic_ns=time.monotonic_ns(), phase=phase, reason=reason,
                       index=index, remaining_sense=state['SENSE'], remaining_comm=state['COMM'],
                       remaining_grids=state['grids'], native_used=state['native'], native_grids=state['native_grids'],
                       grant=state['grant'], deadline_ns=state['deadline'])
            log.write(json.dumps(row)+'\n')
