"""Two reusable request/release slots, immutable per-frame encoder source proofs."""
import os
from pathlib import Path
import signal
import subprocess
import time

from controller import descriptor, checked, load, atomic_json, v2
from helix_isac.communication.encoder_session import RuntimeEncoderSession, EncoderBudget, MATLAB
from helix_isac.durable_payloads import PayloadWriter
from helix_isac.storage import PROJECT, REPO


class Encoder:
    def __init__(self,root,profile,on_admitted=None):
        self.root=root
        self.on_admitted=on_admitted
        self.profile=profile
        self.root.mkdir()
        # Establish the session ancestry once; each generation syncs its own new entry.
        self.parent_writer=PayloadWriter(self.root,anchor=PROJECT/'results')
        self.generation=0
        self.current=self.proc=None
        self.rejected=None

    def wait(self,path,predicate,timeout=120):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            if path.is_file():
                record=load(path)
                if predicate(record):return record
            if self.proc.poll() is not None:raise RuntimeError('MATLAB encoder exited: '+str(self.root/'matlab.log'))
            if (self.root.parent/'STOP_REQUEST.json').exists():raise InterruptedError('encoder STOP')
            time.sleep(.01)
        raise TimeoutError(str(path))

    def start(self):
        wrapper=Path(v2.RuntimeEncoderSession.__init__.__code__.co_filename).parent/'matlab'
        folder=Path(__file__).resolve().parent
        quote=lambda p:str(p).replace("'","''")
        code="addpath('%s'); ring_worker('%s','%s','%s')" % tuple(map(quote,(folder,self.root,wrapper,REPO/'matlab')))
        env=dict(os.environ,MATLAB_PREFDIR=str(self.root/'preferences'))
        self.log=(self.root/'matlab.log').open('xb')
        self.proc=subprocess.Popen([MATLAB,'-batch',code],cwd=REPO,env=env,start_new_session=True,
                                   stdout=self.log,stderr=subprocess.STDOUT)
        self.wait(self.root/'READY.json',lambda r:r['status']=='READY')

    def publish(self,frame):
        if len(load(frame)['transport_blocks'])>64:
            self.rejected=frame
            raise EncoderBudget('JPEG exceeds the canonical 64-TB encoder job')
        number=self.generation
        gen=RuntimeEncoderSession(self.profile,self.root/f'generation_{number:08d}',max_frames=1,max_tbs=64,
                                  tdm_stream=True,durable_parent=self.parent_writer)
        self.current=gen
        gen.ready=True
        gen.process=self.proc
        gen.wait_json=lambda path,timeout=120:self.wait(path,lambda r:True,timeout)
        gen.publish(frame)
        request=dict(generation=number,slot=number%2,config=gen.config_pin)
        atomic_json(gen.root/'RING_REQUEST.json',request)
        atomic_json(self.root/f'REQUEST_{number%2}.json',request)
        if self.on_admitted:self.on_admitted(frame)

    def collect(self):
        gen=self.current
        job=gen.collect()
        gen.seal()
        number=self.generation
        res=self.wait(self.root/f'RELEASE_{number%2}.json',lambda r:r['generation']==number)
        exit_path=gen.root/'WORKER_EXIT.json'
        if (res['slot']!=number%2 or res['config_sha256']!=gen.config_pin['sha256'] or
                res['exit_sha256']!=descriptor(exit_path)['sha256'] or load(exit_path)['accepted_count']!=1):
            raise ValueError('encoder slot release identity')
        atomic_json(gen.root/'RING_RELEASE.json',res)
        target=self.root/f'ENCODE_JOB_{number:08d}.json'
        os.link(job,target)
        self.generation+=1
        self.current=None
        return target

    def close(self):
        if self.current is not None:
            atomic_json(self.current.root/'ABORT.json',dict(reason='session closed'))
        atomic_json(self.root/'END.json',dict(generations=self.generation))
        if self.proc:
            try:self.proc.wait(timeout=12)
            except subprocess.TimeoutExpired:
                os.killpg(self.proc.pid,signal.SIGTERM)
                self.proc.wait(timeout=15)
        if hasattr(self,'log'):self.log.close()
