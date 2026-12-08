"""Two reusable request/release slots, immutable per-frame encoder source proofs."""
import errno
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import time
import traceback

from controller import load, atomic_json, v2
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
        self.lease_deadline_ns=None

    def wait(self,path,predicate,timeout=120,*,audit=None):
        end=time.monotonic()+timeout
        while True:
            if (self.root.parent/'STOP_REQUEST.json').exists():raise InterruptedError('encoder STOP')
            if self.lease_deadline_ns and time.monotonic_ns()>=self.lease_deadline_ns():
                raise InterruptedError('encoder session deadline')
            remaining=end-time.monotonic()
            if remaining<=0:raise TimeoutError(str(path))
            try:
                stream=path.open('rb')
            except FileNotFoundError as exc:
                if exc.errno!=errno.ENOENT or exc.filename!=os.fspath(path):raise
                if audit is not None:
                    if not audit['missing_retries']:
                        audit['first_missing_traceback']=traceback.format_exc()
                    audit['errno']=exc.errno
                    audit['missing_retries']+=1
            else:
                with stream:
                    record=json.load(stream)
                    if predicate(record):
                        if audit is not None:os.fsync(stream.fileno())
                        return record
            if self.proc.poll() is not None:raise RuntimeError('MATLAB encoder exited: '+str(self.root/'matlab.log'))
            time.sleep(min(.01,remaining))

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

    def release(self,gen,timeout=120):
        number=self.generation
        path=gen.root/'WORKER_RELEASE.json'
        audit=dict(path=str(path),generation=number,slot=number%2,config_sha256=gen.config_pin['sha256'],
                   start_ns=time.monotonic_ns(),observed_generation=None,missing_retries=0,stale_retries=0,errno=None)
        def matches(record):
            observed=record['generation']
            audit['observed_generation']=observed
            if type(observed) is not int or not 0<=observed<=number:
                raise ValueError('unexpected encoder release generation')
            if observed<number:
                audit['stale_retries']+=1
                audit['last_stale_generation']=observed
                return False
            return True
        try:
            res=self.wait(path,matches,timeout,audit=audit)
            with (gen.root/'WORKER_EXIT.json').open('rb') as stream:
                data=stream.read()
                os.fsync(stream.fileno())
            worker=json.loads(data)
            if (type(res['slot']) is not int or res['slot']!=number%2 or res['config_sha256']!=gen.config_pin['sha256']
                    or res['exit_sha256']!=hashlib.sha256(data).hexdigest() or worker['status']!='COMPLETE'
                    or any(type(count) is not int or count!=1 for count in (worker['accepted_count'],res['accepted_count']))):
                raise ValueError('encoder slot release identity')
            audit['status']='VERIFIED'
            return res
        except Exception as exc:
            audit.update(status='FAILED',error=type(exc).__name__,failure_errno=getattr(exc,'errno',None),
                         traceback=traceback.format_exc())
            raise
        finally:
            audit.update(end_ns=time.monotonic_ns(),retries=audit['missing_retries']+audit['stale_retries'])
            atomic_json(gen.root/'RELEASE_WAIT.json',audit)

    def collect(self):
        gen=self.current
        job=gen.collect()
        gen.seal()
        number=self.generation
        res=self.release(gen)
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
