"""Actual Python owner through file IPC/AXI to original VHDL slaves and TCC1."""
from pathlib import Path
import os,sys,time

project=Path(__file__).resolve().parents[1];sys.path.insert(0,str(project/'src'))
from helix_isac.storage import atomic_bytes,atomic_json,descriptor,checked,load
from helix_isac.transport.rxr1_control import Reply
from helix_isac.transport.tx_register_control import TxRegisterOwner


def main(root):
    work=root/'work';counter=0;records=[];terminals=[];banks=[];transcript=[]
    now=lambda:time.monotonic_ns()//1000
    def wait(path,deadline):
        while not path.exists():
            if(work/'BRIDGE_EXIT').exists():raise RuntimeError('TX_HOST_GROUP_EXIT')
            if now()>=deadline:raise TimeoutError('TX_HOST_FILE_DEADLINE '+path.name)
            time.sleep(.001)
    wait(work/'TX_REGISTER_READY',now()+10000000)
    def exchange(window,kind,offset,value,deadline):
        nonlocal counter
        if now()>=deadline:raise TimeoutError('TX_HOST_REQUEST_EXPIRED')
        counter+=1;serial=counter
        request=work/f'TX_REQUEST_{serial:06d}.hex'
        data=(' '.join(f'{v:08x}'for v in [serial,window,kind,offset,value,serial%3,3,15])+'\n').encode()
        row=dict(serial=serial,window=window,kind=kind,offset=offset,value=value,publish_started_us=now(),reply=None)
        # Transport visibility is atomic and non-overwriting. Power-loss
        # durability belongs to the separate owner intent/bank barriers; an
        # IPC message is not an accepted command or a recoverable owner.
        pending=request.with_suffix('.pending')
        with pending.open('xb')as stream:stream.write(data)
        os.link(pending,request);pending.unlink()
        row.update(published_us=now(),request=descriptor(request),publish_policy='ATOMIC_LINK_VISIBILITY_NO_FSYNC')
        transcript.append(row);wait(work/f'TX_REPLY_{serial:06d}.ready',deadline)
        reply=work/f'TX_REPLY_{serial:06d}.hex';words=[int(s,16)for s in reply.read_text().split()]
        row['reply']=descriptor(reply)
        if len(words)!=5 or words[:3]!=[serial,window,offset]or words[3]not in range(4):raise RuntimeError('TX_HOST_FILE_ASSOCIATION')
        return words[3],words[4]
    def lane(window):
        def callback(kind,offset,value,deadline):
            response,data=exchange(window,1 if kind=='R'else 2,offset,value,deadline)
            return Reply(kind,offset,response,data)
        return callback
    def sink(attempt,blobs):
        index=len(records)+1;folder=root/'host_barriers'/f'{index:03d}_{attempt["ordinal"]}_{attempt["phase"]}'
        folder.mkdir(parents=True);saved={}
        for name,data in blobs.items():
            path=folder/name;atomic_bytes(path,data);saved[name]=descriptor(path)
        path=folder/'ATTEMPT.json';atomic_json(path,dict(attempt,blobs=saved));pin=descriptor(path);records.append(pin)
        if attempt['phase']=='terminal':terminals.append(pin)
        return pin
    # File/BFM round trips are not the production transport. A prior bounded
    # 5s attempt expired with a preserved24-word prefix; keep it FAILED.
    owner=TxRegisterOwner(lane(0),lane(1),sink,nonce=0x1122334400000010,clock=now,timeout_us=10000000,
                          stop=lambda:(work/'BRIDGE_EXIT').exists())
    def bank(label,value):
        path=root/f'HOST_BANK_{label}.hex';atomic_bytes(path,(''.join(f'{w:08x}\n'for w in value.words)).encode());banks.append(descriptor(path));return value
    try:
        owner.configure();bank('bootstrap',owner.open());bank('arm',owner.arm())
        exchange(2,3,0,0,now()+5000000);bank('two_cp',owner.snapshot())
        prepared_start=len(transcript);reserved=owner.prepare_end(2);prepared=records[-1]
        prepare_rows=transcript[prepared_start:]
        assert reserved==4 and len(prepare_rows)==16
        assert not any((r['window'],r['kind'],r['offset'],r['value'])==(1,2,64,1)for r in prepare_rows)
        end_start=len(transcript);bank('end',owner.end(2));end_rows=transcript[end_start:]
        assert(end_rows[0]['window'],end_rows[0]['kind'],end_rows[0]['offset'],end_rows[0]['value'])==(1,2,64,1)
        prepared_attempt=load(checked(prepared))
        assert owner.attempt['deadline_us']==prepared_attempt['deadline_us']
        exchange(2,3,1,0,now()+5000000);final=bank('final',owner.snapshot())
        assert final.stages==(2,2,2,2,2,2)and final.flags&8 and owner.first_error is None
        for pin in records:checked(pin)
        atomic_json(root/'HOST_TX_TRANSCRIPT.json',dict(scope='SOFTWARE_FILE_ASSOCIATION_TO_AXI_BFM',transactions=transcript))
        atomic_json(root/'HOST_TX_QA.json',dict(status='PASS_ACTUAL_HOST_TCR1_AXI_TCC1',
            nonce=owner.nonce,epoch=owner.epoch,bus_epoch=owner.bus_epoch,last_cookie=owner.last_cookie,
            first_error=owner.first_error,terminal_attempts=terminals,barriers=records,banks=banks,
            transcript=descriptor(root/'HOST_TX_TRANSCRIPT.json'),transport_messages_power_loss_durable=False,owner_barriers_durable=True,
            prepared_end=dict(barrier=prepared,staging_transactions=len(prepare_rows),submit_first_transaction=end_start+1,
                no_submit_during_prepare=True,original_deadline_preserved=True,rf_effect_not_claimed_by_prepare=True),
            backend=descriptor(project/'src/helix_isac/transport/tx_register_control.py'),
            host_actor=descriptor(Path(__file__)),operation_timeout_us=owner.timeout_us,
            full_sdk_or_dsp_continuous_qualified=False,hardware_accessed=False,rf_operations=0))
        atomic_bytes(work/'HOST_DONE',b'actual Host actor completed\n');print('PASS actual Host TCR1/AXI/TCC1',counter,'transactions')
    except BaseException as error:
        atomic_json(root/'HOST_TX_FAILED.json',dict(error=str(error),first_error=owner.first_error,cancel=owner.cancel_attempt,barriers=records,transactions=transcript))
        atomic_bytes(work/'BRIDGE_EXIT',b'TX register Host failure\n');raise


if __name__=='__main__':main(Path(sys.argv[1]).resolve())
