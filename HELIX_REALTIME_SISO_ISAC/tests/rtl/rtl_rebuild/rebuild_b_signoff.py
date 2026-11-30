"""Read-only postprocessor for Rebuild B gates. Refuse empty denominators and changed coverage."""
import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rebuild_a_gates as a
from common import RESULTS, now, sha256


A = RESULTS / 'ps_board_113_integrated_rtl_rebuild_a_003'
AW = RESULTS / 'ps_board_113_integrated_rtl_rebuild_a_003_gates_002/work'
AS = RESULTS / 'ps_board_113_integrated_rtl_rebuild_a_003_dcp_survey_001/work'
ROW7 = 'design_1_i/rx_blocks/packetizer_RT_0/U0/vt_single_sync_inst_3/dff_reg[0]/D'
FIFO = 'design_1_i/udp_stack_0/inst/eth_mac_10g_fifo_inst/rx_fifo/fifo_inst/'
GT = ('rxoutclk_out[0]', 'txoutclk_out[0]', 'txoutclkpcs_out[0]')


def rows(path):
    with path.open() as fd:
        return list(csv.DictReader(fd, delimiter='\t'))


def fields(path):
    return [line.split('\t') for line in path.read_text().splitlines() if line]


def ids(rs, *cols):
    return Counter(tuple(r[col] for col in cols) for r in rs)


def cdc_counts(rs, severity):
    return ids([r for r in rs if r['severity'] == severity], 'id', 'source', 'dest', 'src_clock', 'dst_clock')


def differences(c):
    return [list(k) + [v] for k, v in c.items()]


def count_checks(p):
    return {k:int(v) for k, v in re.findall(r'^\d+\. checking (\w+) \((\d+)\)', p.read_text(), re.M)}


def meth(p):
    return Counter(re.findall(r'^([A-Z]+-\d+)#\d+ ', p.read_text(), re.M))


def xdc_entries(p):
    # Mirrors the survey's b02 command set (including Tcl multiline continuations).
    source = p.read_text()
    variables = dict(re.findall(r'^set (_xlnx_shared_\w+) (.+)$', source, re.M))
    commands = re.findall(r'^(set_(?:false_path|max_delay|min_delay|multicycle_path)\s+[^\n]*(?:\\\n[^\n]*)*)', source, re.M)
    return [re.sub(r'\$(_xlnx_shared_\w+)', lambda m: variables.get(m[1],m[0]), cmd) for cmd in commands]


def skew(p):
    body = p.read_text().split('2. Bus Skew Report Per Constraint')[-1]
    # Each section contains the constraint's endpoint count, worst pair and detailed setup/hold trees.
    parts = re.split(r'^Id:\s*\d+\s*$', body, flags=re.M)
    records = []
    for sec in parts:
        req = re.search(r'^Requirement:\s*([\d.]+)ns\s*\nEndpoints:\s*(\d+)', sec, re.M)
        actual = re.search(r'Actual Bus Skew:\s*([-\d.]+)ns', sec)
        corner = re.search(r'Bus Skew \(Max at (\w+) Process Corner\)', sec)
        sl = re.search(r'Slack \((?:MET|VIOLATED)\)\s*:\s*([-\d.]+)ns', sec)
        if req and actual and sl and corner:
            prefix = sec[:req.start()]
            kind = 'write' if 'wr_ptr_sync_gray' in prefix else ('read' if 'rd_ptr_gray_reg' in prefix else 'other')
            records.append(dict(kind=kind, requirement=float(req[1]), endpoints=int(req[2]), actual=float(actual[1]),
                                corner=corner[1], slack=float(sl[1]), setup='(Setup_' in sec, hold='(Hold_' in sec))
    return records


def gate_fifo(work):
    rs = rows(work/'FIFO_PATHS.tsv')
    proof = {}
    for corner in ('Slow','Fast'):
        select = [r for r in rs if r['tag'].startswith(corner+':')]
        keyset = [(r['tag'].split(':')[1],r['start'][len(FIFO):],r['end'][len(FIFO):]) for r in select]
        pairs = [(f'wr_ptr_sync_gray_reg_reg[{i}]/C', f'wr_ptr_gray_sync1_reg_reg[{i}]/D') for i in range(12)]
        pairs += [(f'rd_ptr_gray_reg_reg[{i}]/C', f'rd_ptr_gray_sync1_reg_reg[{i}]/D') for i in range(12)]
        pairs.append(('wr_ptr_update_reg_reg/C', 'wr_ptr_update_sync1_reg_reg/D'))
        coverage = sorted(keyset) == sorted((m,s,t) for m in ('min','max') for s,t in pairs)
        native = skew(work/f'SKEW_{corner}.rpt')
        extended = [r for r in skew(work/f'CONTROL_RELATIVE_SKEW_{corner}.rpt') if r['requirement'] == 12.8]
        rel = extended[0] if len(extended) == 1 else {}
        # Setup corners of the two successive TX-domain periods; subtract twice the observed
        # same-domain setup uncertainty plus an EXTRA explicit 1 ns guard.
        rpt = (work/f'CONTROL_{corner}_max.rpt').read_text()
        u = re.search(r'Clock Uncertainty:\s+([\d.]+)ns', rpt)
        if not u:
            u = re.search(r'clock uncertainty\s+-([\d.]+)', rpt)
        uncertainty = float(u[1]) if u else None
        min_margin = round(12.8 - rel['actual'] - 2*uncertainty - 1., 3) if rel and uncertainty is not None else None
        split = [float(r['datapath']) for r in select if r['tag'].endswith(':max') and '/wr_ptr_sync_gray_' in r['start']]
        ok_native = sorted((r['kind'], r['requirement'], r['endpoints']) for r in native) == [('read',6.4,12),('write',6.4,12)]
        ok_native = ok_native and all(r['corner']==corner and r['slack']>=0 for r in native)
        ok_data = (coverage and len(split)==12 and rel.get('endpoints')==13 and rel.get('corner')==corner and
                   rel.get('setup') and rel.get('hold') and min_margin is not None and min_margin>0)
        proof[corner] = dict(covered_pairs_and_control=coverage, paths=len(select), native=native,
                             absolute_write_datapath_C_to_D_ns=[min(split),max(split)] if split else [],
                             data_and_control_worst_relative=rel, measured_setup_uncertainty_ns=uncertainty,
                             guard_ns=1.0, lower_bound_after_guard_ns=min_margin, native_ok=ok_native, data_ok=bool(ok_data))
    return dict(corners=proof, ok=all(p['native_ok'] and p['data_ok'] for p in proof.values()))


def gate_exceptions(sw, build):
    base, candidate = rows(AS/'EXC_RECORD.tsv'), rows(sw/'EXC_RECORD.tsv')
    # Use the original XDC statement text to disambiguate -from and -to with the same scope.
    base_x = xdc_entries(A/'impl/work/EFFECTIVE.xdc')
    cand_x = xdc_entries(build/'impl/work/EFFECTIVE.xdc')
    if len(base_x)!=len(base) or len(cand_x)!=len(candidate):
        return dict(baseline_records=len(base),candidate_records=len(candidate),parsed=[len(base_x),len(cand_x)],ok=False)
    flat = lambda v: ' '.join(v.replace('\\',' ').split())
    def signatures(records, commands):
        return Counter((r['scope'], flat(c)) for r,c in zip(records,commands))
    sig_a, sig_b = signatures(base,base_x), signatures(candidate,cand_x)
    removed, added = sig_a-sig_b, sig_b-sig_a
    def dsp_group(r,cmd):
        return r['cmd']=='set_false_path' and re.search(r'-from\s+\[get_cells .*?vt_single_sync\*/dff', cmd) is not None
    def dsp(root,rs,cmd):
        group = {f'exc{r["n"]}':r['scope'] for r,c in zip(rs,cmd) if dsp_group(r,c)}
        paths = [r for r in rows(root/'EXC_PATHS.tsv') if r['tag'] in group and r['start_clock'] and r['start_clock']==r['end_clock']]
        over = [r for r in paths if float(r['datapath'])>4.069]
        ssb = [r for r in over if 'SSB_LBM' in group[r['tag']]]
        return dict(scopes=sorted(group.values()),sameclk=len(paths),over_4p069=len(over),ssb_over=len(ssb),
                    ssb_worst_ns=max((float(r['datapath']) for r in ssb),default=None))
    da, db = dsp(AS,base,base_x), dsp(sw,candidate,cand_x)
    authorized = len(added)==1 and sum(added.values())==1 and all('GPIO_0_tri_o' in cmd and cmd.startswith('set_false_path -to') for _,cmd in added)
    # Gate on unchanged command/scope and object population; routed delays may change.
    ia = Counter((r['scope'],flat(c),r['objects']) for r,c in zip(base,base_x))
    ib = Counter((r['scope'],flat(c),r['objects']) for r,c in zip(candidate,cand_x))
    dropped_pop = ia-ib
    grown_pop = ib-ia
    # b02 reports one worst path per endpoint. Compare per-exception observed populations
    # as well as XDC text; equal scope does not ensure that timing priority stayed the same.
    def metrics_by_signature(records, commands):
        repeats = Counter()
        data = {}
        for row, command in zip(records, commands):
            key = (row['scope'], flat(command))
            repeats[key] += 1
            data[(*key, repeats[key])] = row
        return data
    def clock_pairs(row):
        return Counter({text.rsplit(':',1)[0]:int(text.rsplit(':',1)[1])
                        for text in row['clock_pairs'].split()})
    allowed_pairs = {f'{s}>{t}' for s,t in ((GT[0],GT[1]),(GT[1],GT[0]),(GT[0],GT[2]),(GT[2],GT[0]))}
    left = metrics_by_signature(base,base_x)
    right = metrics_by_signature(candidate,cand_x)
    population = []
    for key in sorted(left.keys() & right.keys()):
        old, new = left[key], right[key]
        counts = {k: [int(old[k]),int(new[k])] for k in ('paths','endpoints','same_clock_paths') if old[k]!=new[k]}
        before,after = clock_pairs(old),clock_pairs(new)
        inc,dec = after-before,before-after
        if counts or inc or dec:
            population.append(dict(scope=key[0],cmd=key[1],a_record=old['n'],b_record=new['n'],counts=counts,
                                   pair_increase=dict(inc),pair_decrease=dict(dec),
                                   gt_only=bool(inc or dec) and (set(inc)|set(dec))<=allowed_pairs
                                           and 'same_clock_paths' not in counts))
    return dict(a_records=len(base), b_records=len(candidate), removed=differences(removed),added=differences(added),
                object_population_removed=differences(dropped_pop), object_population_added=differences(grown_pop),
                per_exception_population_delta=population, dsp_reference=da,dsp_candidate=db,
                ok=not removed and authorized and not dropped_pop and all(r['gt_only'] for r in population) and len(da['scopes'])==len(db['scopes'])==14 and da['scopes']==db['scopes'])


def report(build, root):
    w, sw = root/'work', root/'survey'
    a.BUILD=build; a.REF_CDC=AW/'CDC_WAIVED.rpt'; a.REF_MEASURE=A/'measure/work'; a.WD_REF=AW
    sys.argv += ['--wd-ref', str(AW)]
    g=a.offline(w)
    t=g['timing']['summary']
    g['timing']['ok'] &= all(t[k]==0 for k in ('TNS','THS','TPWS','TNS_failing','THS_failing','TPWS_failing')) and min(t['TNS_total'],t['THS_total'],t['TPWS_total'])>0
    sdc={}
    for desc,p0,p1 in [('all_waivers_ignored',sw/'A_CDC_NO_WAIVER.rpt',w/'CDC_NO_WAIVER.rpt'),
                       ('embedded_only',A/'impl/work/CDC.rpt',w/'CDC_RAW.rpt'),('waived',a.REF_CDC,w/'CDC_WAIVED.rpt')]:
        old,new = a.rv.parse_cdc(p0),a.rv.parse_cdc(p1)
        o,n=cdc_counts(old,'Critical'),cdc_counts(new,'Critical')
        row0 = [r for r in old if r['dest']==ROW7]; row1=[r for r in new if r['dest']==ROW7]
        # The CDC table can retain additional benign chains. The target must positively resolve to the right FF.
        right=any('legacy_slot_recv_reg' in r['source'] and r['severity']!='Critical' and r['src_clock']==GT[1]
                  and r['dst_clock']=='clk_out2_design_1_clk_wiz_0_0' for r in row1)
        sdc[desc]=dict(critical_A=sum(o.values()),critical_B=sum(n.values()),added=differences(n-o),removed=differences(o-n),
                       old_row7=row0,new_row7=row1,ok=bool(old and new and not n-o and len(row0)>=1 and right
                                                          and not any(r['severity']=='Critical' for r in row1)))
    g['cdc'].update(detail=sdc)
    g['cdc']['ok'] &= all(detail['ok'] for detail in sdc.values())
    pins=rows(w/'ROW7.tsv')
    g['row7_direct']=dict(rows=pins,ok=(len(pins)==1 and pins[0]['dest']==ROW7 and pins[0]['drivers']=='1' and
                                       pins[0]['driver'].endswith('/legacy_slot_recv_reg/Q') and
                                       all('/legacy_slot_recv_reg/' in p for p in pins[0]['startpoints'].split()) and bool(pins[0]['startpoints'])))
    p2={r['id']:r for r in rows(w/'STEPS.tsv')}
    g['waivers']=dict(embedded=int((w/'EMBEDDED_WAIVERS.txt').read_text()),applied=p2.get('p02',{}).get('detail'),ok=p2.get('p02',{}).get('detail')=='23')
    a_inputs=json.loads((AS.parent/'RECEIPT.json').read_text())['inputs']
    before=json.loads((root/'RECEIPT.json').read_text())['before']
    pin_set={k: (a_inputs[k]['sha256'],before.get(a_inputs[k]['path'],{}).get('sha256'))
             for k in ('cdc7','critical20','rebuild_a_waivers')}
    g['waivers']['pinned_inputs']=pin_set
    embedded_ref=int((sw/'A_EMBEDDED_WAIVERS.txt').read_text())
    def waiver_cmds(path):
        counts=Counter()
        scope=''
        for line in path.read_text().splitlines():
            if line.startswith('current_instance'):
                scope=line
            elif line.startswith('create_waiver '):
                # Vivado regenerates -timestamp on link; preserve every scope, pin,
                # rule, argument and description in the semantic signature.
                cmd=re.sub(r' -timestamp "[^"]+"', '', line)
                counts[(scope,cmd)]+=1
        return counts
    ref_waivers=waiver_cmds(A/'impl/work/EFFECTIVE.xdc')
    candidate_waivers=waiver_cmds(build/'impl/work/EFFECTIVE.xdc')
    g['waivers'].update(embedded_reference=embedded_ref, emitted_definition_counts=[sum(ref_waivers.values()),sum(candidate_waivers.values())],
                        removed_definitions=differences(ref_waivers-candidate_waivers),added_definitions=differences(candidate_waivers-ref_waivers))
    g['waivers']['ok'] &= g['waivers']['embedded']==embedded_ref and ref_waivers==candidate_waivers and all(a_sha==b_sha for a_sha,b_sha in pin_set.values())
    f2_base=fields(AW/'F2_ENDPOINTS.tsv'); f2=fields(w/'F2_ENDPOINTS.tsv')
    g['f2_endpoints']['ok'] &= (len(f2_base)==123 and Counter(tuple(z) for z in f2)==Counter(tuple(z) for z in f2_base) and bool(g['f2_endpoints']['cdc_rows']))
    keys=lambda p: Counter(tuple(x[:6]) for x in fields(p))
    g['f2_constraints']['ok'] &= len(fields(w/'F2_CONSTRAINTS.tsv'))==4 and keys(w/'F2_CONSTRAINTS.tsv')==keys(AW/'F2_CONSTRAINTS.tsv')
    g['rows_2_3_names']['ok'] &= len(g['rows_2_3_names']['found'])==2 and fields(w/'ROW23.tsv')==fields(AW/'ROW23.tsv')
    wdcols=('bit','clr','q_edge','clr_edge','kind','timed','ignored')
    wr=rows(w/'WD_EDGES.tsv'); wd=ids(wr,*wdcols)
    g['watchdog_windows']['ok'] &= len(wd)==len(wr)==32 and wd==ids(rows(AW/'WD_EDGES.tsv'),*wdcols)
    m,b=a.rv.tools(); mw=build/'measure/work'
    bank_records=[r for p in mw.glob('bank_*.rpt') for r in b.records(p)]
    g['readback']['bank_rows']=len(bank_records)
    g['readback']['bram_rows']=len(rows(mw/'BRAM66_ROUTED.tsv'))
    g['readback']['ok'] &= len(bank_records)==692 and len(rows(mw/'BRAM66_ROUTED.tsv'))==66 and (mw/'ADC_VALID_ROUTED_PIPS.txt').stat().st_size>0 and all(x['rows']>0 and x['identity_same'] for x in g['readback']['fixed_tables'].values())
    def veto_ids(tree):
        return ids([r for r in rows(tree/'impl/work/VETO_RAM.tsv') if r['group']=='ram' and r['corner']=='Slow' and r['mode']=='max' and r['timed_paths']=='1'], 'target','start')
    vv=veto_ids(build)
    g['veto_b']['unique_endpoints']=len(vv)
    g['veto_b']['ok'] &= len(vv)==148 and vv==veto_ids(A)
    method=meth(w/'METHODOLOGY.rpt')
    check=count_checks(w/'CHECK_TIMING.rpt')
    g['methodology']=dict(check_timing=check,counts=dict(method),a_counts=dict(meth(AW/'METHODOLOGY.rpt')),
                            ok=bool(method) and method['TIMING-7']==0 and check.get('no_output_delay')==0 and method['TIMING-18']==0)
    ports=rows(w/'GPIO.tsv')
    check_detail=(w/'CHECK_TIMING.rpt').read_text()
    false_gpio=re.search(r'There are 2 ports with no output delay but user has a false path constraint[^\n]*\s+GPIO_0_tri_o\[0\]\s+GPIO_0_tri_o\[1\]',check_detail)
    g['gpio_static_readback']=dict(ports=ports,ok=len(ports)==2 and {r['pin'] for r in ports}=={'C11','B12'} and
                                   bool(false_gpio) and all(r['standard']=='LVCMOS12' and r['ignored_max']=='1' for r in ports))
    n_route = {k:int(v) for k,v in re.findall(r'# of (routable nets|fully routed nets|nets with routing errors)\.*\s*:\s*(\d+)', (w/'ROUTE.rpt').read_text())}
    g['routed']=dict(counts=n_route,ok=n_route.get('routable nets',0)>0 and n_route.get('fully routed nets')==n_route['routable nets'] and n_route.get('nets with routing errors')==0)
    old=rows(AS/'GT_CROSSINGS.tsv'); new=rows(sw/'GT_CROSSINGS.tsv')
    k1=('start','end','start_clock','end_clock')
    old_set=set(ids(old,*k1)); new_set=set(ids(new,*k1)); diff=new_set-old_set
    ngt=rows(w/'GT_ALL.tsv')
    local=rows(w/'SYNC_DOWNSTREAM.tsv')
    all_tails=Counter(r['tag'] for r in ngt)
    # get_timing_paths returns unconstrained paths by default when no timed paths exist.
    # That default query and -user_ignored can therefore return the same transition.
    numeric_timed=[r for r in ngt if r['tag'].startswith('timed:') and r['slack'].strip()]
    gt_key=ids(ngt,'tag','start','end','src_clock','dst_clock')
    gt_old_end={(r['end'],r['start_clock'],r['end_clock']) for r in old}
    gt_new_end={(r['end'],r['src_clock'],r['dst_clock']) for r in ngt}
    clk=rows(sw/'CLOCK_PROPS.tsv'); ca=rows(AS/'CLOCK_PROPS.tsv')
    sc=lambda z:{r['clock']:(r['period'],r['source_pins']) for r in z if r['clock'] in GT}
    cpair=rows(sw/'GT_PCS_CROSSINGS.tsv')
    e={r['end'] for r in ngt if 'isac_rx_mac_reset.release_pipe' in r['end'] and r['end'].endswith('/CLR')}
    sameclocks=all(r['src_clock']==r['dst_clock'] and r['slack'] and float(r['slack'])>=0 for r in local)
    g['gt_group']=dict(reference_endpoints=len(gt_old_end),candidate_endpoints=len(gt_new_end),primary_disappeared=sorted(old_set-new_set),
                       primary_added=sorted(diff),query_return_counts=dict(all_tails), numeric_timed=len(numeric_timed), unique_query_pin_keys=len(gt_key),row15=sorted(e),pcs_paths=len(cpair),clocks=sc(clk),
                       downstream_paths=len(local),downstream_unique=len(ids(local,'tag','start','end')),downstream_timed=sameclocks,
                       ignored_reasons=dict(Counter(r['exception'] for r in ngt)),ok=len(old)==39 and sum(r['tag'].startswith('timed:') for r in old)==37 and
                       gt_old_end==gt_new_end and not diff and old_set==new_set and all(not r['slack'].strip() and r['exception']=='Asynchronous Clock Groups' for r in new) and
                       not cpair and sc(clk)==sc(ca) and len(sc(clk))==3 and not numeric_timed and bool(all_tails['ignored:max']) and bool(all_tails['ignored:min']) and
                       len(e)==4 and all(r['exception']=='Asynchronous Clock Groups' and not r['slack'].strip() for r in ngt) and len(local)==50 and len(ids(local,'tag','start','end'))==50 and sameclocks)
    # Exhaustive comparison within the documented 128-starts/2000-rows per pair bound.
    # A can report a path both as timed and as user_ignored for overlapping exceptions.
    a_full=rows(sw/'A_GT_ALL.tsv')
    def endpoints(rs):
        return {(r['tag'].split(':')[1],r['start'],r['end'],r['src_clock'],r['dst_clock']) for r in rs}
    ac,bc=endpoints(a_full),endpoints(ngt)
    g['gt_group'].update(expanded_A_paths=len(ac),expanded_B_paths=len(bc),expanded_removed=sorted(ac-bc),expanded_added=sorted(bc-ac))
    g['gt_group']['ok'] &= ac==bc and bool(ac)
    effective = (build/'impl/work/EFFECTIVE.xdc').read_text().replace('\\\n',' ')
    group_lines = [line for line in effective.splitlines() if line.startswith('set_clock_groups') and 'gt_rx_tx_async' in line]
    clock_sections = []
    for line in group_lines:
        for clause in re.split(r'(?:^|\s)-group\s+',line)[1:]:
            clock_sections.append(sorted(c for c in GT if c in clause))
    interaction = [line for line in (sw/'CLKINT.rpt').read_text().splitlines()
                   if any(line.startswith(i) and line[len(i):].lstrip().startswith(j)
                          for i,j in ((GT[0],GT[1]),(GT[1],GT[0])))]
    group_ok = len(group_lines)==1 and sorted(clock_sections)==sorted([[GT[0]],sorted(GT[1:])])
    g['gt_group'].update(effective_group=group_lines, clock_sets=clock_sections, clock_interactions=interaction)
    g['gt_group']['ok'] &= group_ok and len(interaction)==2 and all('Async' in line for line in interaction)
    # Native routed checker re-counts 43 exact sync cells + 12 data FF explicitly excluded.
    xx=rows(w/'REBUILD_B_XDC_CHECK.tsv')
    g['sync_properties']=dict(rows=len(xx),count=sum(r['item'].endswith('_ASYNC_REG') for r in xx),
                             ok=len({r['item'] for r in xx})==len(xx) and all(r['actual']==r['expected'] for r in xx) and
                             sum(r['item'].endswith('_ASYNC_REG') for r in xx)==43 and sum(r['item'].endswith('_bundled_data') for r in xx)==12)
    ce = rows(w/'FRAME_FIFO_CE.tsv')
    g['frame_fifo_ce']=dict(timed=len(ce),unique=len(ids(ce,'tag','start','end')),
                           ok=len(ce)==len(ids(ce,'tag','start','end'))==48 and
                           all(r['src_clock']==r['dst_clock']==GT[1] and r['slack'] and float(r['slack'])>=0 for r in ce))
    g['fifo_timing']=gate_fifo(w)
    g['exceptions']=gate_exceptions(sw,build)
    return g


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--build', type=Path, required=True); parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args=parser.parse_args()
    g=report(args.build.resolve(),args.root.resolve())
    out=dict(status='PASS_CANDIDATE_ONLY' if all(v['ok'] for v in g.values()) else 'GATES_INCOMPLETE_OR_FAILED',
             generated=now(), candidate_sha256=sha256(args.build/'impl/work/final.dcp'), gates=g)
    with args.out.open('x') as fd:
        json.dump(out,fd,ensure_ascii=False,indent=2)
        fd.write('\n')
    print(out['status'], {k:v['ok'] for k,v in g.items()})
