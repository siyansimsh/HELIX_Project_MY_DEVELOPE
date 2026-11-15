"""Constructed Host cases for the exact worker sink and real controller ACK path.

Only event_sink is loaded from its actual script AST; this avoids executing
that script's top-level XSim file bridge. It does not qualify the whole worker,
RTL time, phase, or RF. The separate socket check executes the complete worker.
"""
import ast
from dataclasses import asdict
import os
from pathlib import Path
import tempfile
import unittest

from helix_isac.storage import PROJECT, atomic_bytes, atomic_json, checked, descriptor, load
from helix_isac.transport.rxm1 import Context, Event, PACKETS, packetize
from helix_isac.transport.rxm_socket import Pending
from helix_isac.transport.rxs1 import Binding
from helix_isac.transport.rxr1_control import ControlError
import test_rxr1_control as control_models


SCRIPTS=Path(os.environ.get('HELIX_RX_CONTEXT_SCRIPT_ROOT',str(PROJECT/'scripts')))


def load_actual_sink(root):
    script=SCRIPTS/'rxr1-control-worker'
    tree=ast.parse(script.read_text(),filename=str(script))
    nodes=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=='event_sink']
    if len(nodes)!=1:raise AssertionError('one actual worker event_sink required')
    scope=dict(root=root,events=[],asdict=asdict,atomic_bytes=atomic_bytes,
               atomic_json=atomic_json,descriptor=descriptor,__file__=str(script))
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(script),'exec'),scope)
    return scope


class RxContextRetentionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.scope=load_actual_sink(self.root)
        # Constructed assertions include values above JavaScript's exact integer
        # range. This checks Python durable JSON bytes, not a browser API.
        self.context=Context(nonce=0x123456789abcdef0,epoch=1,sequence=1,flags=31,
            tick=(1<<54)+123,sync_epoch=11,cfo_epoch=13,cpe_epoch=17,nco_epoch=19,
            clock_epoch=97,tick_hz_num=245760000,tick_hz_den=1,tick_domain=1).validate()
        source=load(PROJECT/'results/rxs1_session_003/CROSS_LANGUAGE.json')
        self.raw=checked(source['grids'][0]['raw']).read_bytes()
        self.binding=Binding(self.context.nonce,1,1,2,3,'0'*64,'1'*64,'RTL_COMPONENT_SIMULATION')

    def controller(self):
        fixture=control_models.ControlModelTests(
            'test_event_sink_failure_never_acks_or_erases_received_grid')
        fixture.setUp();self.addCleanup(fixture.tearDown)
        controller,_=fixture.controller(packetize(self.raw,self.context),self.scope['event_sink'])
        self.addCleanup(controller.receiver.stop)
        return controller

    def test_complete_context_and_raw_are_durable_before_real_ack(self):
        controller=self.controller();ack=controller.receiver.acknowledge;observed=[]
        def checked_ack(ids):
            self.assertEqual(controller.receiver.acknowledged_events,0)
            self.assertEqual(len(self.scope['events']),1)
            saved=load(checked(self.scope['events'][0]['receipt']))
            self.assertEqual(saved['context'],asdict(self.context))
            self.assertEqual(saved['received_mask'],(1<<PACKETS)-1)
            self.assertEqual(checked(saved['raw']).read_bytes(),self.raw)
            observed.append(list(ids));return ack(ids)
        controller.receiver.acknowledge=checked_ack
        controller.poll()
        self.assertEqual(observed,[[1]])
        self.assertEqual(controller.receiver.acknowledged_events,1)
        self.assertEqual(controller.receiver.peek(),())
        self.assertFalse(self.binding.qualification()['phase_coherence_qualified'])

    def test_partial_event_keeps_context_mask_and_original_fragment_indices(self):
        fragments=((0,self.raw[:8192]),(2,self.raw[16384:24576]))
        missing=tuple(i for i in range(PACKETS)if i not in (0,2))
        event=Event('PARTIAL_GRID_GAP',1,self.context,received_mask=5,
                    missing_packets=missing,partial_packets=fragments,reason='EXPLICIT_CLOSE')
        receipt=self.scope['event_sink'](Pending(5,event),self.binding)
        saved=load(checked(receipt))
        self.assertEqual(saved['context'],asdict(self.context));self.assertEqual(saved['received_mask'],5)
        self.assertIsNone(saved['raw']);self.assertEqual(tuple(saved['missing_packets']),missing)
        self.assertEqual([(x['index'],checked(x['file']).read_bytes())for x in saved['partial']],list(fragments))
        self.assertEqual(saved['reason'],'EXPLICIT_CLOSE')

    def test_unobserved_grid_retains_absent_context_without_inventing_time(self):
        event=Event('GRID_NOT_OBSERVED',1,reason='HOST_ASSEMBLY_DEADLINE')
        receipt=self.scope['event_sink'](Pending(6,event),self.binding)
        saved=load(checked(receipt))
        self.assertIsNone(saved['context']);self.assertEqual(saved['received_mask'],0)
        self.assertIsNone(saved['raw']);self.assertEqual(saved['partial'],[])
        self.assertEqual(saved['status'],'GRID_NOT_OBSERVED')

    def test_event_json_failure_keeps_context_and_raw_pending_without_ack(self):
        controller=self.controller()
        def fail_event(path,record):
            if Path(path).name=='EVENT.json':raise OSError('unit event JSON persistence failure')
            return atomic_json(path,record)
        self.scope['atomic_json']=fail_event
        with self.assertRaisesRegex(ControlError,'unit event JSON persistence failure'):
            controller.poll()
        self.assertEqual(controller.receiver.acknowledged_events,0)
        self.assertEqual(len(controller.receiver.peek()),1)
        pending=controller.receiver.peek()[0].event
        self.assertEqual(pending.context,self.context);self.assertEqual(pending.raw,self.raw)
        self.assertEqual(self.scope['events'],[])


if __name__=='__main__':unittest.main()
