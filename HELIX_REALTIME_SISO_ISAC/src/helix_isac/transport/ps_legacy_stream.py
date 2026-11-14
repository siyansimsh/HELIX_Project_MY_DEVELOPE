"""Compose full legacy engines with the retained C/full-FFT/one-MAC model."""
import difflib,importlib.util,struct,zlib
from pathlib import Path
from ..storage import PROJECT,load,checked,descriptor,atomic_json,atomic_bytes
from .legacy_duplex import replace_once


EXTRA=r'''
 reg [31:0] ps_reply_data=0;reg ps_reply_valid=0;wire ps_reply_ready;
 wire [63:0] ps_data;wire [7:0] ps_keep;wire ps_valid,ps_last,ps_user;reg ps_ready=1;
 reg [63:0] return_input_data=0;reg return_input_valid=0,return_input_last=0;wire return_input_ready;
 wire [63:0] rf_upload_data;wire rf_upload_valid,rf_upload_last,rf_upload_user;reg rf_upload_ready=0;
 wire [4:0] sm_awaddr,sm_araddr;wire [11:0] bf_awaddr,bf_araddr;wire [31:0] sm_wdata,sm_rdata;
 wire [3:0] sm_wstrb;wire [1:0] sm_bresp,sm_rresp;
 wire sm_awvalid,sm_wvalid,sm_bready,sm_arvalid,sm_rready,sm_awready,sm_wready,sm_bvalid,sm_arready,sm_rvalid;
 wire side_info_completed=0;wire tx_init,rx_init,udp_local_resetn,rf_local_resetn;
 wire [63:0] ps_accepted,ps_serialized,rf_accepted,rf_serialized;wire [31:0] legacy_faults;
 wire observed_header;wire [15:0] observed_port,observed_length;
 assign sm_awaddr=bf_awaddr[4:0];assign sm_araddr=bf_araddr[4:0];
 isq_register_bfm #(.SINGLE_OUTSTANDING(0)) sm_bus(
  .axi_clk(udp_clk),.s_awaddr(bf_awaddr),.s_awvalid(sm_awvalid),.s_awready(sm_awready),
  .s_wdata(sm_wdata),.s_wstrb(sm_wstrb),.s_wvalid(sm_wvalid),.s_wready(sm_wready),
  .s_bresp(sm_bresp),.s_bvalid(sm_bvalid),.s_bready(sm_bready),
  .s_araddr(bf_araddr),.s_arvalid(sm_arvalid),.s_arready(sm_arready),
  .s_rdata(sm_rdata),.s_rresp(sm_rresp),.s_rvalid(sm_rvalid),.s_rready(sm_rready));
 integer legacy_ps_file,legacy_upload_file,legacy_return_file,ps_words=0,upload_words=0,return_words=0;
 reg return_start=0,return_done=0;reg [71:0] legacy_stim[0:127];
 reg held_ps=0,held_upload=0;reg [73:0] held_ps_word;reg [64:0] held_upload_word;
 initial begin
  legacy_ps_file=$fopen("LEGACY_PS.hex","w");legacy_upload_file=$fopen("LEGACY_UPLOAD.hex","w");legacy_return_file=$fopen("LEGACY_RETURN.hex","w");
  wait(return_start);
  for(integer q=0;q<32;q=q+1)begin
   repeat(3)@(negedge rf_clk);return_input_data=64'ha17e000000000000+q;return_input_last=q%7==6;return_input_valid=1;
   do @(posedge rf_clk);while(!return_input_ready);
   @(negedge rf_clk);return_input_valid=0;
  end
  return_done=1;
 end
 always @(negedge udp_clk)ps_ready=udp_cycles%5!=0;
 always @(negedge rf_clk)rf_upload_ready=udp_cycles%7!=0;
 always @(posedge udp_clk)begin
  if(udp_local_resetn)begin
   if(held_ps)check(ps_valid && {ps_user,ps_last,ps_keep,ps_data}===held_ps_word,"legacy PS held data");
   held_ps=ps_valid && !ps_ready;held_ps_word={ps_user,ps_last,ps_keep,ps_data};
   if(ps_valid && ps_ready)begin check(!ps_user,"legacy PS USER");ps_words=ps_words+1;$fdisplay(legacy_ps_file,"%016h %02h %1h",ps_data,ps_keep,ps_last);end
   check(legacy_faults==0,"legacy serializers");
  end
 end
 always @(posedge rf_clk)begin
  if(rf_local_resetn)begin
   if(held_upload)check(rf_upload_valid && {rf_upload_last,rf_upload_data}===held_upload_word,"legacy RF held data");
   held_upload=rf_upload_valid && !rf_upload_ready;held_upload_word={rf_upload_last,rf_upload_data};
   if(rf_upload_valid && rf_upload_ready)begin upload_words=upload_words+1;$fdisplay(legacy_upload_file,"%016h %1h",rf_upload_data,rf_upload_last);end
   if(return_input_valid && return_input_ready)begin return_words=return_words+1;$fdisplay(legacy_return_file,"%016h %1h",return_input_data,return_input_last);end
  end
 end
 task sm_write(input [11:0] a,input [31:0] d);reg [1:0] b;begin
  sm_bus.write_reg(a,d,15,0,2,b);check(b==0,"SM AXI write");
 end endtask
 task legacy_operation;integer t,fd;reg [31:0] d;reg [1:0] b;begin
  case(kind)
   16:begin
    check(udp_local_resetn && rf_local_resetn,"legacy domain release");
    sm_write(0,0);sm_write(4,16);sm_write(8,8);sm_write(12,32);
    sm_write(16,16);sm_write(20,8);sm_write(24,32);
    for(t=4;t<=24;t=t+4)begin
     sm_bus.read_reg(t,2,d,b);check(b==0 && d==(t%12==4?16:t%12==8?8:32),"SM geometry readback");
    end
    sm_write(0,32'hc0000000);return_start=1;
   end
   17:begin
    check(offset>=1 && offset<=3 && data>0 && data<=128,"legacy fresh frame");
    $readmemh($sformatf("LEGACY_RX_%0d.hex",offset),legacy_stim,0,data-1);
    for(t=0;t<data;t=t+1)begin @(negedge mac_rx_clk);xgmii_rx_data=legacy_stim[t][63:0];xgmii_rx_ctrl=legacy_stim[t][71:64];end
    @(negedge mac_rx_clk);xgmii_rx_data=64'h0707070707070707;xgmii_rx_ctrl=255;
    repeat(384)@(negedge udp_clk);$fflush(legacy_ps_file);reply_data=ps_words;
   end
   18:begin
    check(ps_words==3,"fresh PS payload complete");ps_reply_data=data;
    @(negedge udp_clk);ps_reply_valid=1;
    do @(posedge udp_clk);while(!ps_reply_ready);
    @(negedge udp_clk);ps_reply_valid=0;
   end
   19:begin
    wait(upload_words==32 && return_words==32 && return_done && owner_completed[64+:64]==4);
    repeat(32)@(negedge udp_clk);
    check(ps_accepted==1 && ps_serialized==1 && rf_accepted==2 && rf_serialized==2,"legacy packet accounting");
    check(lifetime_valid && lifetime_faults==0 && legacy_faults==0,"legacy lifetime");
    fd=$fopen("LEGACY_COUNTS.json","w");
    $fdisplay(fd,"{\"upload_words\":%0d,\"return_words\":%0d,\"ps_words\":%0d,\"ps_packets\":%0d,\"return_packets\":%0d,\"legacy_completed\":%0d,\"inputs_at_legacy_completion\":%0d,\"selected_at_legacy_completion\":%0d}",upload_words,return_words,ps_words,ps_serialized,rf_serialized,owner_completed[64+:64],inputs,selected);$fclose(fd);
    $fclose(legacy_ps_file);$fclose(legacy_upload_file);$fclose(legacy_return_file);
   end
  endcase
 end endtask
'''


def prepare_legacy(root,pins,inputs):
    from .legacy_rx import arp_request
    from .shared_control_rx import udp_body
    from .control_rx_ingress import xgmii
    archive=root/'source_archive';work=root/'work'
    retained=descriptor(PROJECT/'results/legacy_lifetime_cdc_003/LEGACY_RX_RECEIPT.json');r=load(checked(retained));pins.append(retained)
    assert r['status']=='PASS';binary=r['binary'];checked(binary);pins.append(binary)
    for pin in r['compile_inputs']:
        checked(pin);pins.append(pin);origin=Path(pin['path'])
        if '/source_archive/' in pin['path'] and origin.suffix in ['.c','.h']:
            relative=pin['path'].split('/source_archive/',1)[1]
            assert descriptor(archive/relative)['sha256']==pin['sha256']
    payload=b'HRC1'+bytes(range(252));ps=b'readReg 0x00000005\n'
    rows=[]
    for index,(kind,body) in enumerate([('ARP',arp_request()),('UPLOAD',udp_body(payload,10001)),('PS',udp_body(ps,10000))],1):
        wire=body+zlib.crc32(body).to_bytes(4,'little');words=xgmii(wire)
        path=root/f'fresh/LEGACY_{index}_{kind}.bin';atomic_bytes(path,wire)
        target=work/f'LEGACY_RX_{index}.hex';atomic_bytes(target,''.join(f'{c:02x}{d:016x}\n' for d,c in words).encode())
        inputs.extend([descriptor(path),descriptor(target)]);rows.append(dict(index=index,kind=kind,wire=descriptor(path),stimulus=descriptor(target),words=len(words)))
    atomic_json(root/'LEGACY_INPUT.json',dict(retained=retained,binary=binary,frames=rows,upload_payload_hex=payload.hex(),ps_payload_hex=ps.hex(),device_reads_are_host_stubs=True))
    inputs.append(descriptor(root/'LEGACY_INPUT.json'))
    origin=archive/'tests/rtl/ps_data_native_tb.sv';text=origin.read_text()
    text=text.replace('ps_data_native_tb','ps_legacy_native_tb').replace('ps_data_mac_island #(','ps_legacy_data_mac_island #(').replace('dut.','dut.core.')
    for token in ['reg [63:0] legacy_data','reg [7:0] legacy_keep','reg  legacy_valid','reg  legacy_last','reg  legacy_user','reg  legacy_rx_ready']:
        text=replace_once(text,token,token.replace('reg','wire',1))
    start=text.index(' task send_legacy;');end=text.index(' end endtask',start)+len(' end endtask')
    text=text[:start]+text[end:];text=replace_once(text,' initial begin wait(input_start);send_legacy();end','')
    for token in ['legacy_data=0;','legacy_keep=0;','legacy_valid=0;','legacy_last=0;','legacy_user=0;','legacy_rx_ready=0;','legacy_rx_ready=1;','legacy_keep=255;']:
        text=replace_once(text,token,'')
    instance=next(line for line in text.splitlines(True) if line.startswith(' ps_legacy_data_mac_island #('))
    text=replace_once(text,instance,'');text=replace_once(text,' ps_axi128_bfm bus(.*);\n','')
    text=replace_once(text,' native_file_probe probe(',EXTRA+'\n'+instance+' ps_axi128_bfm bus(.*);\n native_file_probe probe(')
    text=replace_once(text,'    default:$fatal(1,"unknown native operation");','    16,17,18,19:legacy_operation();\n    default:$fatal(1,"unknown native operation");')
    target=root/'ps_legacy_native_tb.sv';atomic_bytes(target,text.encode())
    atomic_bytes(root/'LEGACY_FIXTURE.diff',''.join(difflib.unified_diff(origin.read_text().splitlines(True),text.splitlines(True))).encode())
    # The common analysis is a sealed derivation: allow Ethernet minimum padding
    # for the four-byte PS reply. All C/FFT/RXR/TERM identity checks are retained.
    common=archive/'src/helix_isac/transport/ps_data_native.py';source=common.read_text()
    source=replace_once(source,"raw==axis['data']+zlib.crc32(axis['data']).to_bytes(4,'little')","raw==axis['data'].ljust(60,b'\\0')+zlib.crc32(axis['data'].ljust(60,b'\\0')).to_bytes(4,'little')")
    analysis=root/'legacy_common_analysis.py';atomic_bytes(analysis,source.encode())
    atomic_bytes(root/'LEGACY_ANALYSIS.diff',''.join(difflib.unified_diff(common.read_text().splitlines(True),source.splitlines(True))).encode())
    inputs.extend(descriptor(root/name) for name in ['ps_legacy_native_tb.sv','LEGACY_FIXTURE.diff','legacy_common_analysis.py','LEGACY_ANALYSIS.diff'])
    return target


def analyze_legacy(root):
    spec=importlib.util.spec_from_file_location('helix_isac.transport._legacy_common_analysis',root/'legacy_common_analysis.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.analyze_native(root)
    q=load(root/'QA.json');atomic_json(root/'COMMON_QA.json',q)
    c=load(root/'LEGACY_C_QA.json');binding=load(root/'LEGACY_INPUT.json');counts=load(root/'work/LEGACY_COUNTS.json')
    assert c['status']=='PASS_FRESH_PS_BYTES_TO_ORIGINAL_C_PARSER' and c['payload_hex']==binding['ps_payload_hex']
    assert c['address']==5 and c['value']==0xcafe0005 and c['reads']==c['replies']==1
    def words(name,last_column):
        return [tuple(int(v,16) for v in line.split()) for line in (root/'work'/name).read_text().splitlines()]
    ps=words('LEGACY_PS.hex',2);actual=b''.join(d.to_bytes(8,'little')[:k.bit_count()] for d,k,last in ps)
    assert actual.hex()==c['payload_hex'] and [last for d,k,last in ps]==[0,0,1]
    upload=words('LEGACY_UPLOAD.hex',1);payload=bytes.fromhex(binding['upload_payload_hex'])
    assert upload==[(int.from_bytes(payload[i:i+8],'little'),int(i%128==120)) for i in range(0,256,8)]
    returns=words('LEGACY_RETURN.hex',1);assert returns==[(0xa17e000000000000+i,int(i%7==6)) for i in range(32)]
    from .full_path import sum16
    frames=[checked(row['frame']).read_bytes() for row in q['frames'] if row['owner']==1];arp=[];replies=[];rf=[]
    for raw in frames:
        assert zlib.crc32(raw[:-4]).to_bytes(4,'little')==raw[-4:]
        if raw[12:14]==b'\x08\x06':arp.append(raw);continue
        ip=raw[14:34];length=int.from_bytes(ip[2:4],'big');udp=raw[34:14+length]
        assert sum16(ip)==65535 and ip[12:]==bytes.fromhex('c6336402c0000201') and ip[9]==17
        assert int.from_bytes(udp[4:6],'big')==len(udp) and sum16(ip[12:]+b'\0\x11'+udp[4:6]+udp)==65535
        assert not any(raw[14+length:-4]);ports=struct.unpack('!HH',udp[:4])
        if ports==(10000,42000):replies.append(udp[8:])
        else:assert ports==(10001,10001);rf.append(udp[8:])
    expected=(bytes.fromhex('0200000000020200000000010806')+struct.pack('!HHBBH',1,0x800,6,4,2)+bytes.fromhex('020000000001c6336402020000000002c0000201')).ljust(60,b'\0')
    assert arp==[expected+zlib.crc32(expected).to_bytes(4,'little')]
    assert replies==[c['value'].to_bytes(4,'little')] and [len(p) for p in rf]==[128,128]
    assert b''.join(rf)==b''.join(value.to_bytes(8,'little') for value,last in returns)
    assert counts['upload_words']==counts['return_words']==32 and counts['legacy_completed']==4
    assert 0<counts['inputs_at_legacy_completion']<15360
    q.update(status='PASS_FULL_LEGACY_ENGINES_RETAINED_C_FULL_FFT_ONE_MAC',common_qa=descriptor(root/'COMMON_QA.json'),legacy_native=descriptor(root/'LEGACY_C_QA.json'),legacy_counts=counts,
        legacy_arp_sm_engine_integrated=True,legacy_wire_kinds=dict(arp=1,ps=1,sm_return=2),legacy_upload_words=32,legacy_return_words=32,
        original_ascii_parser_executed=True,legacy_ps_device_access_is_host_stub=True,sm_axi_is_model_bfm=True,
        source_kind='new arithmetic full FFT; fresh ARP/PS/RF Ethernet; actual retained C HRT and original C ASCII reply; synthetic SM return',
        legacy_reset_fault_matrix_qualified=False,aggregate_legacy_fault_irq_integrated=False)
    atomic_json(root/'QA.json',q)
