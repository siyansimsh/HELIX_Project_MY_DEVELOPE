"""Explicitly omit ILA; never report an arm/trigger/export that did not occur."""
import subprocess
from pathlib import Path
import json


def validate_no_ila(a):
    expected=dict(input_ila_arms=0,input_ila_collects=0,frequency_ila_arms=0,
                  frequency_ila_collects=0,rearm=0,retry=0)
    if (a.get('live_execution_authorized') is not True or
        any(a.get(k) for k in ('mock_only','offline_fixture','test_fixture')) or
        a.get('approved_observer_budget') != expected or
        a.get('ila_arms') != 0 or a.get('ila_collects') != 0 or
        a.get('ila_chunk_indices') != [] or a.get('observation_mode') != 'NO_ILA'):
        raise ValueError('FAST_DEMO_REQUIRES_EXPLICIT_ZERO_ILA_POLICY')


class ChunkObserver:
    def __init__(self, root, auth, chunk, authority_validator):
        self.auth,self.chunk,self.validator=auth,chunk,authority_validator
        self.proc=None
        self.result=dict(status='NOT_REQUESTED',scope='NO_ILA_DEMO_POLICY',
                         ila_arms=0,ila_collects=0,hardware_manager_processes=0)

    def start(self):
        self.validator(self.auth,self.chunk)
        validate_no_ila(json.loads(Path(self.auth).read_text()))

    def signal(self, token):
        if token not in ('CHUNK_DONE','CANCEL'):
            raise ValueError('Unexpected completion token')

    def finish(self):
        return dict(self.result)
