"""Same HSC/SDK0/SDK1 actor, with explicit profile and RTL I/Q consumer."""
import sys,time
from pathlib import Path
from helix_isac.storage import load
from dma0_rtl_checks import main
from lbm_rtl_checks import LbmActor,LbmBridge

class SampleBridge(LbmBridge):
    def wait(self,path):
        if getattr(self,'waiting_kind',None) not in [100,101,102]:return super().wait(path)
        deadline=time.monotonic()+180
        while not path.exists():
            if (self.work/'BRIDGE_EXIT').exists() or (self.root/'STOP_REQUEST.json').exists():raise InterruptedError('sample model stop')
            if time.monotonic()>=deadline:raise TimeoutError(str(path))
            time.sleep(.0005)
    def access(self,kind,offset=0,value=0):
        original=(kind,offset,value);cfg=load(self.root/'LBM_RTL_INPUT.json')
        if kind==94:assert super().access(100,cfg['control'],cfg['storage_bytes'])[1]==0
        if kind==93:kind,offset,value=101,0,cfg['samples']
        if kind==97:kind=102
        result=super().access(kind,offset,value);self.rows[-1]['requested_lbm_operation']=original
        return result

if __name__=='__main__':main(Path(sys.argv[1]).resolve(),actor_type=LbmActor,bridge_type=SampleBridge,config_name='LBM_RTL_INPUT.json')
