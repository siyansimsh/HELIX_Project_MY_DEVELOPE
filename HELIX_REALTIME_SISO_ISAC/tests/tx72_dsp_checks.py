"""One real-handler SDK/MAC actor, actual P3 status, and complete TX DSP."""
import ctypes as C
import sys,time
from pathlib import Path
from helix_isac.storage import load
from dma0_rtl_checks import main
from tx72_sdk_checks import Tx72Bridge,Tx72Actor,READ,WRITE,DELAY


class Tx72DspBridge(Tx72Bridge):
    def __init__(self,root,*args):
        super().__init__(root,*args)
        regions=load(root/'TX72_DSP_INPUT.json')['control_regions']
        def location(address):
            for region in regions:
                if region['base']<=address<region['base']+region['bytes'] and address%4==0:
                    return region,address-region['base']
            raise ValueError('address outside saved model register regions')
        def read(_,address,out):
            try:
                region,offset=location(address)
                operation=120 if region['name']=='sm' else 124
                out[0],response=self.access(operation,offset+region['selector'])
                self.rows[-1]['original_handler_address']=address
                self.rows[-1]['original_handler_region']=region['name']
                return 0 if response==0 else -1
            except BaseException as error:self.errors.append(repr(error));return -1
        def write(_,address,value):
            try:
                region,offset=location(address)
                operation=121 if region['name']=='sm' else 125
                _,response=self.access(operation,offset+region['selector'],value)
                self.rows[-1]['original_handler_address']=address
                self.rows[-1]['original_handler_region']=region['name']
                return 0 if response==0 else -1
            except BaseException as error:self.errors.append(repr(error));return -1
        self.handler_callbacks=READ(read),WRITE(write),self.handler_callbacks[2]
        assert self.lib.hjt_configure(*self.handler_callbacks,None)==0

    def wait(self,path):
        if getattr(self,'waiting_kind',None) not in [91,126]:
            return super().wait(path)
        deadline=time.monotonic()+1800
        while not path.exists():
            if (self.work/'BRIDGE_EXIT').exists() or (self.root/'STOP_REQUEST.json').exists():
                raise InterruptedError('TX72 DSP drain stopped')
            if time.monotonic()>=deadline:raise TimeoutError(str(path))
            time.sleep(.001)


class Tx72DspActor(Tx72Actor):
    expected_handler_counts=(20,12,10,1)

    def configure_tx(self,cfg):
        dsp=load(self.root/'TX72_DSP_INPUT.json')
        # All five writes and readbacks use the original C handlers through the
        # same HSC/SDK/MAC. This operation only keeps model clocks running.
        assert self.bridge.access(127,0,1)[1]==0
        for row in dsp['register_configuration']:
            address=row['address'];value=row['value']
            self.command(f'writeReg {address} {value}\n'.encode())
            self.command(f'readReg {address}\n'.encode(),value)

    def after_grid(self,slot):
        # Respect the original single-frame P3 monitor; the next whole grid is
        # offered only after its predecessor's actual qualified completion.
        assert self.bridge.access(126,slot,(slot+1)*123776)[1]==0
        base=next(r['base'] for r in load(self.root/'TX72_DSP_INPUT.json')['control_regions'] if r['name']=='upsample')
        self.command(f'readReg {base+12}\n'.encode(),0xd3011111 if slot==0 else 0xd3012222)


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve(),actor_type=Tx72DspActor,bridge_type=Tx72DspBridge,config_name='TX72_LBM_INPUT.json')
