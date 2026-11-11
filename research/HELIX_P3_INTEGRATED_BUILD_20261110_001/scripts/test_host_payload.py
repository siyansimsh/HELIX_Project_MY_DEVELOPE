from pathlib import Path
import subprocess,json,hashlib
T=Path(__file__).resolve().parents[1];R=T.parents[1];E=T.parent/'HELIX_E1_ATTENUATION_ENTRY_20261108_001'
s=(E/'acquisition_001/source/e1_tx_preservation_test.cpp').read_text()
s=s.replace('#include "e1_status.hpp"','#include "e1_status.hpp"\n#include "../host/p3_contract.hpp"')
s=s.replace('    std::unique_ptr<e1_status::Collector> status;', '''    std::unique_ptr<e1_status::Collector> status;
    std::unique_ptr<p3::Guard> guard;
    uint32_t p3raw=0xd3000000;int64_t ticks=0;
    std::map<uint32_t,uint32_t> regs{{0xB000C000,0},{0xB000C004,1},{0xB000B000,0x3890c8},{0xB000B004,0x26b66},{0xB0011040,0x80000000},{0xB0011044,0x80000000},{0xB0011048,0},{0xB001104c,3},{0xB0011050,0x80000000},{0xB0011054,0x80000000}};''')
s=s.replace('        if(with_status)status=', '''        if(with_status)guard=std::make_unique<p3::Guard>(
         [&](uint32_t a){return a==p3::Guard::status_addr?p3raw:regs[a];},
         [&](uint32_t a,uint32_t v){regs[a]=v;p3raw=v?0xd3010000:0xd3000000;},
         [&](){return ticks;},[&](int64_t d){ticks+=d;},[](const char*,uint32_t){});
        if(with_status)status=''')
s=s.replace('if(status)status->collect(e1_status::kBaseline,read);}', 'if(status)status->collect(e1_status::kBaseline,read);if(guard)guard->prepare({});}')
s=s.replace('        calls.push_back(index<0?', '        if(guard)guard->before_tx();\n        calls.push_back(index<0?')
s=s.replace('void wait_priming_completion_barrier(){calls.push_back("BARRIER_WAIT");}', 'void wait_priming_completion_barrier(){calls.push_back("BARRIER_WAIT");if(guard){p3raw=0xd3011111;guard->wait_output_complete("PRIMING");}}')
s=s.replace('void enable_rx(){calls.push_back("RX_ENABLE");}', 'void enable_rx(){if(guard)assert(guard->completed()==1);calls.push_back("RX_ENABLE");}')
s=s.replace('        return status?status->receive_then_snapshot(receive,read):receive();', '        auto capture=[&](){return status?status->receive_then_snapshot(receive,read):receive();};\n        if(guard){p3raw=0xd3012222;return guard->receive_then_complete(capture);}\n        return capture();')
s=s.replace('void observe_after_measured(){calls.push_back("LEGACY_AFTER");}', 'void observe_after_measured(){if(guard)assert(guard->completed()==2);calls.push_back("LEGACY_AFTER");}')
s=s.replace('E1_TX_SEND_CORE_PRESERVATION_PASS','P3_TX_SEND_CORE_PRESERVATION_PASS')
f=T/'tests/p3_tx_preservation_test.cpp';f.write_text(s)
r=json.loads((E/'tests/NATIVE_TX_PRESERVATION_RECEIPT.json').read_text());a=r['compile_command'];a=[str(f) if x.endswith('/e1_tx_preservation_test.cpp') else str(T/'tests/p3_tx_preservation_test') if x.endswith('/e1_tx_preservation_test_002') else x for x in a];a.insert(6,'-I'+str(E/'acquisition_001/source'))
p=subprocess.run(a,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(T/'logs/host_payload_compile.log').write_text(p.stdout);assert p.returncode==0,p.stdout
b=[str(T/'tests/p3_tx_preservation_test'),str(R),str(T/'tests/tx_preservation')]
p=subprocess.run(b,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(T/'logs/host_payload_test.log').write_text(p.stdout)
(T/'receipts/HOST_PAYLOAD_TEST.json').write_text(json.dumps({'compile_command':a,'execute_command':b,'exit_code':p.returncode,'no_real_network_calls':True,'method':'Original acquire and udp_socket::send; link-wrapped all network syscalls; exact 72 datagram comparison; priming done before RX; measured done before observer/cleanup','source_sha256':hashlib.sha256(f.read_bytes()).hexdigest()},indent=2)+'\n');print(p.stdout);assert p.returncode==0
