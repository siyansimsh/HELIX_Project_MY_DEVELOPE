#!/usr/bin/env python3
"""Clone sealed E2 simulation inputs into P3; never mutate E2 or production."""
from pathlib import Path
import difflib
import hashlib
import json
import shutil

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
E2 = REPO/'research/HELIX_E1_RX_ATTENUATION_E2_TX_GAP_20261107_001/e2'


def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024), b''):
            h.update(b)
    return h.hexdigest()


def save(p, obj):
    with Path(p).open('x') as f:
        json.dump(obj, f, indent=2)
        f.write('\n')


def main():
    assert not (HERE/'fixed').exists()
    identity = json.loads((E2/'fixtures/IDENTITY.json').read_text())
    for k,v in identity['fixtures'].items():
        assert sha(E2/'fixtures'/f'{k}.bin') == v['sha256']
    shutil.copytree(E2/'fixtures',HERE/'fixtures')
    preservation = {}
    old_manifest = json.loads((E2.parent/'INTEGRITY.json').read_text())
    for rel, pin in old_manifest['sha256'].items():
        p=E2.parent/rel
        assert sha(p)==pin, p
        preservation[str(p)]=pin
    for check in json.loads((E2/'SOURCE_CONTRACT.json').read_text())['checks']:
        for key in ('source','archived'):
            p=Path(check[key])
            preservation[str(p)]=sha(p)
    for group, names in [('original',['S3']),('fixed',['S0','S1','S2','S3'])]:
        for name in names:
            src=E2/'runs'/name
            dst=HERE/group/'runs'/name
            shutil.copytree(src/'inputs', dst/'inputs')
            for d in ('logs','reports','receipts'):(dst/d).mkdir()
            shutil.copy2(src/'STIMULUS.json',dst/'STIMULUS.json')
            # Relocate only paths in inherited inputs. Payload and schedule unchanged.
            for f in (dst/'inputs').rglob('*'):
                if f.is_file():
                    s=f.read_text()
                    s=s.replace(str(src),str(dst)).replace(str(E2/'fixtures'),str(HERE/'fixtures'))
                    f.write_text(s)
            if group=='fixed':
                shutil.copy2(HERE/'candidate/src/tx_buffer_top.v',dst/'inputs/src/tx_buffer_top.v')
                target=dst/'inputs/rtl/TxUpsampleIFS_top.vhd'
                prior=target.read_text()
                observer=prior[prior.index('-- SIMULATION-ONLY observer;'):]
                candidate=(HERE/'candidate/rtl/TxUpsampleIFS_top.vhd').read_text()
                candidate=candidate.replace('use IEEE.NUMERIC_STD.ALL;',
                    'use IEEE.NUMERIC_STD.ALL;\nuse STD.TEXTIO.ALL;\nuse IEEE.STD_LOGIC_TEXTIO.ALL;')
                candidate=candidate.replace('end Behavioral;',observer)
                candidate=candidate.replace('serializer_half"','serializer_half,actual_fifo_rd,starvation_fault"')
                candidate=candidate.replace('    writeline(f,l); cycle:=cycle+1;',
                    '    sep(l); write(l,b0_rd_safe);\n    sep(l); write(l,b1_fault);\n    writeline(f,l); cycle:=cycle+1;')
                target.write_text(candidate)
                tb=dst/'inputs/prefix_tb.sv'
                monitor='''
  integer reserve_f;
  initial begin
    reserve_f=$fopen("RESERVE_PATH","w");
    $fdisplay(reserve_f,"cycle,reset,input_valid,input_ready,input_last,collect_count,collect_age,committed,fault,fault_code,output_valid,output_ready,output_last,release_count");
  end
  always @(posedge rf_clk) begin
    $fdisplay(reserve_f,"%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d",rfcycle,phy_tx_rst,cdc_valid,cdc_ready,cdc_last,buffer_dut.collect_count,buffer_dut.collect_age,buffer_dut.frame_committed,buffer_dut.frame_fault,buffer_dut.frame_fault_code,buffer_valid,ofdm_ready,buffer_last,buffer_dut.release_count);
  end
'''.replace('RESERVE_PATH',str(dst/'reservation.csv'))
                text=tb.read_text()
                assert text.count('endmodule')==1
                tb.write_text(text.replace('endmodule',monitor+'\nendmodule'))
            # Validate all IP component/model parameters (only absolute paths relocated).
            ips={}
            for f in (dst/'inputs/ip').glob('*/*.xci'):
                a=json.loads((src/'inputs/ip'/f.parent.name/f.name).read_text())['ip_inst']['parameters']
                b=json.loads(f.read_text())['ip_inst']['parameters']
                aa=json.dumps(a['component_parameters']).replace(str(src),str(dst))
                assert aa==json.dumps(b['component_parameters'])
                assert a['model_parameters']==b['model_parameters']
                ips[f.stem]=dict(component_parameters=b['component_parameters'],model_parameters=b['model_parameters'])
            save(dst/'SOURCE_IDENTITY.json',dict(parent=str(src),stimulus_sha256=sha(src/'STIMULUS.json'),
                unchanged_ip_settings=ips,
                inputs={str(f.relative_to(dst)):sha(f) for f in (dst/'inputs').rglob('*') if f.is_file()}))
    save(HERE/'PRESERVED_INPUTS.json',preservation)
    save(HERE/'FIX_CONTRACT.json',dict(status='PREPARED_NOT_VALIDATED',
        fixed_frame_words=12180,frequency_fifo_depth=16384,upsample_fifo_depth=8192,
        time_domain_frame_words=15472,ip_configuration_changed=False,
        incomplete_policy='sticky fault and no output; total collection deadline 1048576 RF clocks after first accepted word; reset required',
        acceptance='original S3 replay must reproduce; fixed S0/S1/S2/S3 six ordered transactions each; original E2 numerical helper/count/TLAST/continuous-time rules',
        expected_complex_per_frame=dict(fir_input=30944,fir_output=247552),
        excluded=['RF','board commands','BOOT build','full bitstream build','production RTL edits','P1 expansion','P2','E3','E4'],
        original_results=str(E2/'FINAL_RESULT.json')))
    print('Prepared original S3 and fixed S0/S1/S2/S3; sealed E2 input integrity verified')


if __name__=='__main__':main()
