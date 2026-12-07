"""Terminal-only renewals. Native owns the RF deadline, including when Python stalls."""
import os
import select
import sys
import termios
import threading
import time
from helix_isac.storage import atomic_json, descriptor, load

NS=1_000_000_000
now=time.monotonic_ns


def request_stop(root,reason):
    path=root/'STOP_REQUEST.json'
    try:
        with path.open('x') as f:
            import json
            json.dump(dict(reason=reason,monotonic_ns=now()),f)
            f.flush()
            os.fsync(f.fileno())
    except FileExistsError:
        pass


class Lease:
    def __init__(self,root,cfg,deadline,config_sha,extension,gate):
        self.root,self.cfg,self.deadline,self.previous=root,cfg,deadline,config_sha
        self.extension,self.gate=extension,gate
        self.amount=cfg['limits']['seconds']
        self.number=0
        self.state='ACTIVE'
        self.end=threading.Event()
        self.error=None
        self.thread=threading.Thread(target=self.watch,name='terminal-renewal')
        self.folder=root/'authorizations'
        self.folder.mkdir(exist_ok=True)
        self.publish()

    def publish(self):
        atomic_json(self.root/'LEASE.json',dict(state=self.state,deadline_ns=self.deadline,number=self.number,
                    extension_seconds=self.extension,authorized_seconds=self.amount))

    def watch(self):
        try:self.loop()
        except BaseException as error:
            self.error=str(error)
            request_stop(self.root,'RENEWAL_IO_ERROR')

    def loop(self):
        pending=None
        offered=False
        eof=False
        while not self.end.wait(.05):
            if (self.root/'STOP_REQUEST.json').exists():return
            t=now()
            if pending:
                ack=self.folder/f'accepted_{self.number+1}.json'
                if ack.is_file():
                    accepted=load(ack)
                    grant=load(pending)
                    if accepted['grant']['sha256']!=descriptor(pending)['sha256'] or int(accepted['deadline_ns'])!=grant['deadline_ns']:
                        raise ValueError('native renewal acknowledgment')
                    self.previous=descriptor(pending)['sha256']
                    self.number+=1
                    self.amount+=self.extension
                    self.deadline=grant['deadline_ns']
                    if self.gate:
                        with self.gate.lock:self.gate.deadline=self.deadline
                    self.state='ACTIVE'; self.publish()
                    print(f'續期 {self.number} 已生效，累計授權 {self.amount} 秒。',flush=True)
                    pending=None;offered=False
                    continue
            if t>=self.deadline:
                self.state='EXPIRED';self.publish();return
            if self.deadline-t>60*NS or pending:continue
            if not offered:
                self.state='RENEWAL_DUE'; self.publish()
                # Discard pretyped answers on the physical control terminal.
                if sys.stdin.isatty():termios.tcflush(sys.stdin.fileno(),termios.TCIFLUSH)
                print(f'續期提示：剩餘 {(self.deadline-t)/NS:.1f} 秒。延長 {self.extension} 秒，'
                      f'另加 {self.extension} SENSE、{self.extension} COMM。請在此終端輸入 yes 或 no。',flush=True)
                offered=True
            if eof or self.state=='DECLINED':continue
            if not select.select([sys.stdin],[],[],0)[0]:continue
            line=sys.stdin.readline()
            if not line:eof=True;continue
            answer=line.strip()
            confirmed=now()
            if confirmed>=self.deadline:return
            if answer not in ('yes','no'):
                print('請輸入 yes 或 no；未確認會在原期限收尾。',flush=True);continue
            base=dict(schema='P3_DEMO_RENEWAL_V3',number=self.number+1,run_id=self.cfg['run_id'],
                      mode=self.cfg['mode'],config_sha256=descriptor(self.root/'P3_SESSION_CONFIG.json')['sha256'],
                      previous_sha256=self.previous,previous_deadline_ns=self.deadline,confirmed_ns=confirmed,
                      confirmed_unix_ns=time.time_ns(),decision=answer)
            if answer=='no':
                atomic_json(self.folder/f'declined_{self.number+1}.json',base)
                self.state='DECLINED'; self.publish();continue
            usage=load(self.root/'USAGE.json') if (self.root/'USAGE.json').exists() else {}
            grids=int(usage.get('used',{}).get('total_grids',0))
            base.update(extension_seconds=self.extension,deadline_ns=self.deadline+self.extension*NS,
                        cumulative_authorized_seconds=self.amount+self.extension,
                        observed_reserved_grids=grids,cumulative_reserved_rf_seconds=grids*123776/245760000)
            pending=self.folder/f'renew_{self.number+1}.json'
            atomic_json(pending,base)
            self.state='WAIT_NATIVE_ACK'; self.publish()

    def start(self):
        self.thread.start();return self

    def close(self):
        self.end.set()
        self.thread.join()
