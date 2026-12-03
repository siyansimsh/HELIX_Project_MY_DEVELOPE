"""Collect receipts without starting tools or mutating source or image registrations."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from raw_pack import collect

HERE=Path(__file__).resolve().parents[3]
OUT=HERE/'results/p3pduA_agc_fix_001'
BASE=HERE/'results/p3pdu_build_001'
DUT=HERE/'src/rtl/p3pdua/automatic_gain_control_v1_0.v'


def read(p):
    return json.loads(p.read_text())


def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(4*1024**2),b''): h.update(chunk)
    return h.hexdigest()


def main():
    unit=read(OUT/'UNIT.json')
    assert unit[1]['rtl_sha256']==sha(DUT)
    model=read(OUT/'CLOSED_MODEL.json')
    counter=read(OUT/'POLARITY_COUNTEREXAMPLE.json')
    csr=read(OUT/'rx_csr/RECEIPT.json')
    assert csr==read(HERE/'results/p3p_build_001/xsim_rx_001/RECEIPT.json') and csr['status']=='PASS'
    tx={}
    for n in (16,64):
        case=OUT/f'tx{n}_host/RECEIPT.json'
        if not case.is_file(): tx[n]=None;continue
        a,b=read(case),read(HERE/f'results/p3pdu_tx{n}_001/RECEIPT.json')
        assert a['status']=='PASS' and a['dac_words']==n*123776 and a['evidence']==b['evidence']
        assert a['dac_frame_sha256']==b['dac_frame_sha256'] and a['dut_sha256']==b['dut_sha256']
        tx[n]=dict(status='PASS',dac_words=a['dac_words'],receipt=str(case.relative_to(OUT)),sha256=sha(case))
    rx={}
    for label in ('legacy','candidate','normal16','normal64'):
        path=OUT/f'RX_{label}.json'
        if not path.exists():
            rx[label]=None;continue
        a=read(path)
        assert a['status']=='PASS'
        rx[label]=dict(status=a['status'],windows=len(a['windows']),words_and_counts=a['words_and_counts'],sha256=sha(path))
        if label.startswith('normal'):
            wire=OUT/(label+'_WIRE.json')
            if not wire.exists(): collect(OUT,label,a)
            rx[label]['wire_receipt_sha256']=sha(wire)
    host=read(OUT/'host_tests/HOST.json') if (OUT/'host_tests/HOST.json').is_file() else None
    image=read(OUT/'BOOT_MANIFEST.json') if (OUT/'BOOT_MANIFEST.json').exists() else {}
    route=read(OUT/'ROUTE.json') if (OUT/'ROUTE.json').exists() else {}
    if route:
        clocks={}
        for key in ('worst_setup','worst_hold'):
            txt=(OUT/(key+'.rpt')).read_text()
            clocks[key]={k:re.search(r'^'+k+r'\s+clock\s+true\s+(\S+)',txt,re.M)[1]
                         for k in ('STARTPOINT_CLOCK','ENDPOINT_CLOCK')}
        route['clocks']=clocks
    return dict(scope='OFFLINE_ONLY',dut_sha256=sha(DUT),parent_boot_sha256='4b759bd182f5724ed9f1c83a04c1d7bb5f5cb8db5f5da38c2141e8f6894ec959',
        host_identity_validation=host,gain_limit_q8=2047,gain_limit=2047/256,unit=unit,model_windows={k:v['windows'] for k,v in model.items()},
        closed_scenario=dict(adc_rms=85,complex_noise_rms=15,vref=800,seed=2),
        tx_fresh=tx,rx_xsim=rx,rx_csr=csr,route=route,package=image,
        all_gates_pass=bool(image and route.get('closed') and all(tx.values()) and all(rx.values())),
        physical_status='NOT_RUN',historical_negative_control=dict(reversed_windows_vs_w1=counter['reversed_vs_w1'],
        within_window=counter['reversed_within'],real_rf_source='BOOT02 P3PD RDGUI Burst_3'),
        method=dict(nominal='two real AGCs on each RF edge, one common SSB/packet_sync and OFDM demod after cycle-level equality; raw words are before UDP',
                    model='validated fixed-point estimator and detector, impulse-response surrogate for decimators; independent end-to-end RTL listed separately'),
        notes=['Parent and candidate OOC boundary has 369 matching pin-to-net connections.',
               'First invocation stopped before place: input_ila.tcl overwrote base. Second invocation stopped at create-exclusive pin inventory. Third isolates both Tcl scope and receipt directory.',
               'Sandbox XSim startup returned a Tcl exception; host-context repeats are the signoff runs.'])


if __name__=='__main__':
    result=main()
    (OUT/'REVIEW.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    lines=['## 最新收據','']
    for label,t in result['tx_fresh'].items():
        lines.append(f"- TX N={label}　" + (f"新 XSim 全部 {t['dac_words']:,} words 與父版相符。" if t else '新 XSim 完整收據待產生。'))
    for label,r in result['rx_xsim'].items():
        lines.append(f"- RX {label}　" + (f"XSim PASS，{r['windows']} 窗，{r['words_and_counts']['raw_words']:,} 個 OFDM 輸出 words。" if r else 'XSim 完整收據待產生。'))
    route=result['route']
    if route:
        t=route['timing_ns']
        data=route['resources_delta']
        clocks=route['clocks']
        usage={row.split('|')[1].strip():float(row.split('|')[4]) for row in route['reuse']}
        lines.append(f"最差 setup 在 {clocks['worst_setup']['ENDPOINT_CLOCK']} 的 OFDM ILA 記憶體；最差 hold 在 {clocks['worst_hold']['ENDPOINT_CLOCK']} 的 TX UPS FIR。current reuse 為 cells {usage['Cells']:.2f}%、nets {usage['Nets']:.2f}%。")
        lines.extend(['',f"Routed WNS {t['wns']:+.3f} ns，WHS {t['whs']:+.3f} ns，TNS {t['tns']:.3f} ns。差額 "+'、'.join(f"{k} {v:+g}" for k,v in data.items())+'。',
            '[最差 setup](worst_setup.rpt) · [最差 hold](worst_hold.rpt) · [Cell／net reuse](reuse.rpt) · [整板資源](util.rpt) · [路由摘要](ROUTE.json)'])
    if result['package']:
        lines.extend(['',f"BOOT_P3PDUA.bin SHA-256　`{result['package']['hashes']['BOOT_P3PDUA.bin']}`。拆包逐 byte 核對 FSBL、PMUFW、APP 相同，PL 符合新 bitstream。[BOOT 與分區 manifest](BOOT_MANIFEST.json)"])
    if result['host_identity_validation']:
        receipt=read(OUT/'host/BUILD_RECEIPT.json')
        lines.extend(['',f"Host SHA-256　`{receipt['binary']['sha256']}`。P3PD、P3PDU、P3PDUA 及錯誤 name/SHA 組合經編譯後核對；localhost 分別回收 16、64、3×16 框。[Host 建置](host/BUILD_RECEIPT.json) · [身分與模擬](host_tests/HOST.json)"])
    else:
        lines.extend(['','P3PDUA 的 RF Host 身分登錄及 localhost 驗證待完成。'])
    report=OUT/'REPORT.md'
    if report.exists():
        body=report.read_text().split('\n## 最新收據')[0].rstrip()
        if result['all_gates_pass']:
            body=body.replace('**目前候選尚未放行寫卡。**','**指定離線關卡已通過，實板驗證待當次授權。**')
        report.write_text(body+'\n\n'+'\n'.join(lines)+'\n')
    print(result['all_gates_pass'])
