"""Real loopback Host datagrams, one contiguous XGMII stimulus, then CPU drain."""
import ctypes as C,fcntl,os,socket,subprocess,sys,time,zlib
from pathlib import Path
from helix_isac.storage import load,checked,descriptor,atomic_json,atomic_bytes
from helix_isac.processes import process_identity,publish_terminal
from helix_isac.transport.shared_control_rx import udp_body
from helix_isac.transport.control_rx_ingress import xgmii
from helix_isac.transport.platform_mac import decode_xgmii
from ssb_session_full_checks import SessionActor

def decode_dma_rows(rows):
    """Only KEEP-selected bytes are payload; reject unknown active bits."""
    assert rows
    result=bytearray()
    for index,line in enumerate(rows):
        data,mask,end=line.split();keep=int(mask,16);last=int(end,16)
        assert len(data)==16 and 0<keep<=255 and keep&(keep+1)==0 and last==int(index==len(rows)-1)
        result.extend(int(data[14-2*i:16-2*i],16) for i in range(keep.bit_count()))
    assert len(result)<=8192
    return bytes(result)

class BurstActor(SessionActor):
    def received(self,ticket):
        assert self.bridge.access(64,ticket)[1]==0
        pin=descriptor(self.bridge.work/f'PS_DMA_RX_{ticket}.hex');rows=checked(pin).read_text().splitlines();payload=decode_dma_rows(rows)
        assert self.info(0,8)==[2,ticket]
        lib=self.actor_lib;rx=lib.hmp_buffer(self.bridge.fixture,0);C.memset(rx,0xa5,8192);C.memmove(rx,payload,len(payload));lib.hmp_completion(self.bridge.fixture,0,5,len(payload))
        return payload,pin
    def receive_host(self,sock,peer=None):
        deadline=time.monotonic()+30
        while time.monotonic()<deadline:
            if (self.bridge.work/'BRIDGE_EXIT').exists() or (self.root/'STOP_REQUEST.json').exists():raise InterruptedError('burst group stop')
            try:
                raw,sender=sock.recvfrom(16384);assert sender[0]=='127.0.0.1' and (peer is None or sender==peer)
                return raw,sender,time.monotonic_ns()
            except socket.timeout:pass
        raise TimeoutError('original Host datagram deadline')
    def actual_reply(self,expected):
        assert self.bridge.access(49)[1]==0
        frames,_,_=decode_xgmii((self.bridge.work/'XGMII.hex').read_text().splitlines());raw=frames[-1]
        assert raw[-4:]==zlib.crc32(raw[:-4]).to_bytes(4,'little') and raw[42:46]==expected.to_bytes(4,'little')
        path=self.root/f'fresh/HOST_REPLY_{expected:08x}.bin';atomic_bytes(path,raw)
        return raw[42:46],descriptor(path)
    def burst_wire(self,payloads):
        self.wire_serial+=1;n=self.wire_serial;rows=[];pins=[]
        for i,payload in enumerate(payloads):
            body=udp_body(payload,10000).ljust(60,b'\0');raw=body+zlib.crc32(body).to_bytes(4,'little');rows.extend(xgmii(raw))
            pin=self.root/f'fresh/HOST_BURST_WIRE_{i}.bin';atomic_bytes(pin,raw);pins.append(descriptor(pin))
        assert len(rows)<=4096
        atomic_bytes(self.bridge.work/f'BULK_WIRE_{n}.hex',''.join(f'{c:02x}{d:016x}\n' for d,c in rows).encode())
        value,response=self.bridge.access(62,n,len(rows));assert response==0 and value==10
        return pins
    def run_tail(self):
        self.freeze_prefix();root=self.root;self.client_binding=load(root/'BURST_INPUT.json');client=load(checked(self.client_binding['client']['input']));binary=checked(client['binary'])
        lib=self.actor_lib;first=len(self.bridge.rows);dma=[];wire=[];datagrams=[];host_payloads=[];peer=None;child=None;record=None;registry=None
        runtime=root.parents[1]/'state/runtime';assert runtime.is_dir() and runtime==Path(self.client_binding['runtime_directory'])
        folder=root/'host_client';folder.mkdir();out=(folder/'stdout').open('xb');err=(folder/'stderr').open('xb');sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        sock.bind(('127.0.0.1',0));sock.settimeout(.05)
        try:
            assert self.info(4,7,8,9)==[9,10,9,9] and self.arm()==0
            argv=[str(binary),str(sock.getsockname()[1]),str(root/'SESSION_SOURCE.bin')]
            atomic_json(folder/'COMMAND.json',dict(argv=argv,cwd=str(root),identity_gate_before_exec=True,only_loopback_ephemeral_ports=True,binary=client['binary']))
            with (runtime/'.operation.lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX)
                gate='import os,sys;assert sys.stdin.buffer.read(1)==b"G";os.execv(sys.argv[1],sys.argv[1:])'
                child=subprocess.Popen([sys.executable,'-c',gate,*argv],cwd=root,stdin=subprocess.PIPE,stdout=out,stderr=err)
                record=dict(pid=child.pid,process_identity=process_identity(child.pid),root=str(folder),kind='OFFLINE_ORIGINAL_HOST_SSB_BURST_CLIENT',hardware_accessed=False);assert record['process_identity']
                registry=runtime/f'PROCESS_SSB_BURST_HOST_{child.pid}_{record["process_identity"]["start_ticks"]}.json'
                atomic_json(folder/'PROCESS.json',record);atomic_json(registry,record);child.stdin.write(b'G');child.stdin.close()
            command,peer,stamp=self.receive_host(sock);assert command.split()==[b'loadSSB',str(len(self.data)).encode()]
            command_path=root/'fresh/HOST_LOAD_COMMAND.bin';atomic_bytes(command_path,command);datagrams.append(dict(ordinal=0,length=len(command),received_monotonic_ns=stamp))
            wire.append(self.send(command));payload,pin=self.received(10);dma.append(pin);assert payload==command
            self.bridge.pending_kind=1;self.bridge.tx_started=False;assert self.step()==0 and self.controller_diagnostics()[0]['phase']==3
            before=len(self.permits);ack_bank=self.retire_ascii(16)
            assert self.controller_diagnostics()[0]['phase']==4 and self.info(0,8)==[1,10] and len(self.permits)==before
            assert ack_bank['bank'][10]==16 and ack_bank['retired']==1
            reply,pin=self.actual_reply(16);wire_replies=[pin];assert sock.sendto(reply,peer)==4
            ack_owners=self.info(4,7,8,9);assert ack_owners==[10,11,10,10]
            for i,offset in enumerate(range(0,len(self.data),8192)):
                raw,_,stamp=self.receive_host(sock,peer);assert raw==self.data[offset:offset+8192]
                path=root/f'fresh/HOST_BULK_{i}.bin';atomic_bytes(path,raw);host_payloads.append(descriptor(path));datagrams.append(dict(ordinal=i+1,length=len(raw),received_monotonic_ns=stamp))
            next_command,_,stamp=self.receive_host(sock,peer);assert next_command.split()==[b'readReg',b'0x00000006']
            next_path=root/'fresh/HOST_NEXT_COMMAND.bin';atomic_bytes(next_path,next_command);datagrams.append(dict(ordinal=len(host_payloads)+1,length=len(next_command),received_monotonic_ns=stamp))
            assert self.info(0,8)==[1,10] and self.info(4,7,8,9)==ack_owners
            # No hsc_step/arm or model IOC between ACK retirement and this
            # single contiguous XGMII operation for the complete Host burst.
            wire.extend(self.burst_wire([checked(p).read_bytes() for p in host_payloads]+[next_command]))
            assert self.bridge.access(66,0)[1]==0 and self.bridge.access(66,1)[1]==0
            after_burst=self.info(4,7,8,9);assert after_burst==ack_owners and self.info(0,8)==[1,10]
            parts=[]
            for i,p in enumerate(host_payloads):
                assert self.step()==0;ticket=11+i;payload,pin=self.received(ticket);dma.append(pin);parts.append(payload);assert payload==checked(p).read_bytes() and self.step()==0
            assert self.loaded==self.data and self.controller_diagnostics()[0]['phase']==5
            last_ticket=self.info(8)[0];assert self.step()==0 and self.info(0,8)==[1,last_ticket]
            self.loader_ready=True;assert self.step()==3 and self.info(0,8)==[1,last_ticket]
            assert self.arm()==0;payload,pin=self.received(last_ticket+1);dma.append(pin);assert payload==next_command
            self.bridge.tx_started=False;assert self.step()==0;next_bank=self.retire_ascii(0xcafe0006)
            reply,pin=self.actual_reply(0xcafe0006);wire_replies.append(pin);assert sock.sendto(reply,peer)==4
            code=child.wait();publish_terminal(record,registry,returncode=code);child=None;assert code==0
            out.close();err.close();assert 'PASS original Host burst' in (folder/'stdout').read_text()
            d,u,b=self.controller_diagnostics();received=root/'SESSION_RECEIVED.bin';atomic_bytes(received,C.string_at(self.buffer,len(self.data)));assert received.read_bytes()==self.data==b''.join(parts)
            assert self.bridge.access(65,0,last_ticket+1)[1]==0
            host=dict(status='PASS_ORIGINAL_HOST_UNPACED_BURST_TO_SAME_C_RTL_OWNER',command_payload=descriptor(command_path),next_command_payload=descriptor(next_path),bulk_payloads=host_payloads,wire_replies=wire_replies,datagrams=datagrams,datagram_lengths=[len(v) for v in parts],all_bulk_and_next_command_received_before_cpu_bulk_arm=True,entire_xgmii_burst_before_cpu_bulk_arm=True,rtl_remaining_in_after_burst=0,rtl_deferred_before_cpu_bulk_arm=True,rx_packets_before_burst=10,rx_packets_after_burst=10,owner_sequences_before_burst=ack_owners,owner_sequences_after_burst=after_burst,original_host_function_bodies_unmodified=True,receive_timeout_us=client['receive_timeout_us'],physical_timeout_qualified=False,host_returncode=code,client_input=self.client_binding['client']['input'],client_process=descriptor(folder/'PROCESS.json'),client_terminal=descriptor(folder/'PROCESS_TERMINAL.json'),client_stdout=descriptor(folder/'stdout'),client_stderr=descriptor(folder/'stderr'),hardware_accessed=False)
            atomic_json(root/'HOST_BURST_QA.json',host)
            atomic_json(root/'SESSION_FULL_C_QA.json',dict(status='PASS_FRESH_HSC_ORIGINAL_HOST_BURST',controller=d,upload=u,mode=b,received=descriptor(received),dma_packets=dma,wire_inputs=wire,datagram_lengths=[len(v) for v in parts],load_ack_before_bulk_rx=True,ack_bank_before_retirement=ack_bank,ack_owner_sequences=ack_owners,next_bank_before_retirement=next_bank,next_command_waited_for_ready=True,final_owner_sequences=self.info(4,7,8,9),model_s2mm_permits=self.permits,runtime_libraries=descriptor(root/'SESSION_RUNTIME_LIBRARIES.json'),source_rows=self.bridge.rows[first:],callback_errors=self.callback_errors,host_burst=descriptor(root/'HOST_BURST_QA.json'),mode_and_wire_csr_fresh=True,actual_dma_ioc_cache_and_loader=False,physical_reserved_ddr_or_firmware=False,hardware_accessed=False))
        finally:
            sock.close()
            if child is not None:
                code=child.wait();publish_terminal(record,registry,returncode=code)
            out.close();err.close()
