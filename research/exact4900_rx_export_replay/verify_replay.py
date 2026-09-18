#!/usr/bin/env python3
"""Independent extraction and A/B verification; new outputs only, no simulation."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def save(p,obj):
    with Path(p).open('x') as f: json.dump(obj,f,indent=2,ensure_ascii=False); f.write('\n')

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('run',type=Path); ap.add_argument('output',type=Path)
    args=ap.parse_args(); run=args.run.resolve(); out=args.output.resolve()
    if out.exists(): raise FileExistsError(out)
    out.mkdir(parents=True)
    summaries={}; payloads={}; checks={}
    for arm in ('early','late'):
        p=run/arm; summary=json.loads((p/'analysis/summary.json').read_text())
        assert summary['functional_pass'] and summary['all_stage_contract_pass']
        payload=bytearray(); fragments=[]; fragment_start=0; phase_counts={}
        previous={}; periods={}; records=0
        with (p/'trace/stages.csv').open() as f:
            for row in csv.DictReader(f):
                records+=1
                stage=row['stage']; t=int(row['time_ps'])
                if stage in previous:
                    periods.setdefault(stage,set()).add(t-previous[stage])
                previous[stage]=t
                if stage!='export_out' or row['reset']!='0' or row['valid']!='1' or row['ready']!='1': continue
                phase_counts[row['phase']]=phase_counts.get(row['phase'],0)+1
                if row['phase']!='10': continue
                assert row['keep']=='ff'
                payload.extend(int(row['data'],16).to_bytes(8,'little'))
                if row['last']=='1':
                    fragments.append(dict(index=len(fragments),start_byte=fragment_start,
                        end_byte=len(payload),length=len(payload)-fragment_start,
                        udp_cycle=int(row['cycle']),time_ps=t))
                    fragment_start=len(payload)
        expected=Path(summary['expected']).read_bytes()
        assert bytes(payload)==expected
        assert [f['length'] for f in fragments]==[8192]*11+[7328]
        assert phase_counts=={'10':12180}
        for stage,dt in periods.items(): assert dt==({6400} if stage in ('cdc_out','export_out') else {4069})
        max_count=0; full_cycles=0; drop_enabled_samples=0; end=None
        with (p/'trace/state.csv').open() as f:
            for row in csv.DictReader(f):
                if row['phase']!='10': continue
                max_count=max(max_count,int(row['buffer_count0'])+int(row['buffer_count1']))
                full_cycles+=row['buffer_full']=='1'
                drop_enabled_samples+=row['buffer_wr_en']=='0'
                end=row
        with (out/(arm+'_export_sim.bin')).open('xb') as f: f.write(payload)
        save(out/(arm+'_fragments.json'),fragments)
        checks[arm]=dict(output_bytes=len(payload),output_sha256=hashlib.sha256(payload).hexdigest(),
            fragment_count=len(fragments),fragment_lengths=[f['length'] for f in fragments],
            accepted_by_phase=phase_counts,max_observed_buffer_words=max_count,
            sampled_buffer_full=full_cycles,sampled_buffer_write_disabled=drop_enabled_samples,
            clock_periods_ps={k:sorted(v) for k,v in periods.items()},
            csv_sha256=sha(p/'trace/stages.csv'),summary_sha256=sha(p/'analysis/summary.json'),
            process=json.loads((p/'receipts/process.json').read_text()),
            final_sampled_state=end)
        payloads[arm]=bytes(payload); summaries[arm]=summary
    assert payloads['early']==payloads['late']
    assert checks['late']['max_observed_buffer_words']==12180
    before=json.loads((run/'source_before.json').read_text())
    repo=Path(__file__).resolve().parents[2]
    after={p:sha(repo/p) for p in before}
    assert before==after
    save(out/'verification.json',dict(status='PASS',arms=checks,
        cross_arm_payload_byte_exact=True,protected_sources_unchanged=before==after,
        protected_source_count=len(before),
        scope='Offline source-level complete-grid export, not live UDP, arbitrary backpressure or all-lifecycle qualification',
        timing_note='CSV uses %0d and is genuinely ps (RF delta4069, UDP delta6400). Console AXI_WRITE/MODEL_ACK uses %0t with global 1fs display precision; its time_ps text label is wrong and must be divided by1000 to interpret ps. Original logs preserved.',
        checker_sha256=sha(Path(__file__).with_name('analyze_export.py')),
        verifier_sha256=sha(__file__)))
    print(json.dumps({arm:{k:v for k,v in d.items() if k in ('output_bytes','fragment_count','max_observed_buffer_words','output_sha256')} for arm,d in checks.items()},indent=2))

if __name__=='__main__': main()
