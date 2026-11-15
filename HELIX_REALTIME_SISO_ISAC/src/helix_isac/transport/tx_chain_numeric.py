"""Source-bound, no-fit IFFT/CP/FIR oracle for saved completed TX traces."""
from pathlib import Path
import re
import numpy as np
from helix_isac.storage import load,checked,descriptor,atomic_json
from helix_isac.transport.fft_numeric import read_complex_pairs,signed_words,error_metrics

def analyze(root,out,contract,fir_contract,dac_contract):
    root=Path(root);out=Path(out);assert not out.exists();out.mkdir()
    r=load(root/'RECEIPT.json');assert r['status']=='PASS' and r['mode'] in ['tx-chain','tx72-dsp']
    cfg=load(root/'TX_INPUT.json');assert cfg['case']==0;q=load(root/'QA.json');d=load(checked(dac_contract));n=load(checked(contract));f=load(checked(fir_contract))
    assert any(pin['path']==d['wrapper']['path'] and pin['sha256']==d['wrapper']['sha256'] for pin in r['pins'])
    assert descriptor(root/'work/FIR_UPSAMPLE_X8.mif')['sha256']==f['mif']['sha256']
    checked(q['input']);checked(q['grid']);checked(q['ofdm']);checked(q['dac'])
    for step in r['commands']:
        assert step['returncode']==0
        for key in ['command','process','terminal','stdout','stderr']:checked(step[key])
    files={name:descriptor(root/'work'/name) for name in ['TX_IFFT_INPUT.tsv','TX_IFFT_OUTPUT.tsv','TX_SCALED.tsv','TX_CP.tsv','TX_FIR_INPUT.tsv','TX_FIR_OUTPUT.tsv','TX_DAC.tsv','TX_OFDM.tsv','TX_GRID.tsv','TX_LOAD.tsv']}
    atomic_json(out/'INPUT.json',dict(receipt=descriptor(root/'RECEIPT.json'),qa=descriptor(root/'QA.json'),configuration=descriptor(root/'TX_INPUT.json'),contract=contract,fir_contract=fir_contract,dac_contract=dac_contract,traces=files,hardware_accessed=False))
    results={};failure=None
    try:
        canonical=b''.join(checked(pin).read_bytes() for pin in cfg['canonical_grids']);w=np.frombuffer(canonical,dtype='<i2').reshape(-1,4);reals=w[:,:2].reshape(-1);imags=w[:,2:].reshape(-1)
        grid=(reals+1j*imags).reshape(28,1740)
        bins=np.zeros((28,2048),dtype=np.complex128);bins[:,154:1894]=grid;expected_frequency=np.fft.ifftshift(bins,axes=1).reshape(-1)
        frequency=read_complex_pairs(checked(files['TX_IFFT_INPUT.tsv']),16,columns=(0,1));core=read_complex_pairs(checked(files['TX_IFFT_OUTPUT.tsv']),27,columns=(0,1));scaled=read_complex_pairs(checked(files['TX_SCALED.tsv']),16,columns=(0,1))
        results['frequency_input']=error_metrics(frequency,expected_frequency);assert results['frequency_input']['different']==0,'IFFT frequency-bin placement'
        ideal=(np.fft.ifft(frequency.reshape(-1,2048),axis=1)*2048).reshape(-1)
        results['ifft_core']=error_metrics(core,ideal);assert results['ifft_core']['evm_rms']<=n['ifft_core_max_relative_rms'],'fixed-point IFFT numerical error'
        predicted_scaled=signed_words(core.real.astype(np.int64)>>7,16)+1j*signed_words(core.imag.astype(np.int64)>>7,16)
        results['scaled']=error_metrics(scaled,predicted_scaled);assert results['scaled']['different']==0,'IFFT output bit slice'
        samples=scaled.reshape(2,14,2048);cp=np.concatenate([np.r_[samples[slot,sym,-length:],samples[slot,sym]] for slot in range(2) for sym,length in enumerate(n['cp_lengths'])])
        observed_cp=read_complex_pairs(checked(files['TX_CP.tsv']),16,columns=(0,1));results['cp']=error_metrics(observed_cp,cp);assert results['cp']['different']==0,'CP suffix/length'
        def bus(name):
            v=np.array([int(line.split()[0],16) for line in checked(files[name]).read_text().splitlines()],dtype=np.uint64)
            parts=np.column_stack([(v>>shift)&65535 for shift in [0,16,32,48]]).astype(np.int64);parts=signed_words(parts,16)
            if name=='TX_DAC.tsv':return parts[:,[0,2]].reshape(-1)+1j*parts[:,[1,3]].reshape(-1)
            return parts[:,:2].reshape(-1)+1j*parts[:,2:].reshape(-1)
        ofdm=bus('TX_OFDM.tsv');results['wrapper_fifo']=error_metrics(ofdm,cp);assert results['wrapper_fifo']['different']==0,'OFDM output FIFO sequence'
        fir_in=[]
        for row in checked(files['TX_FIR_INPUT.tsv']).read_text().splitlines():
            real,imag=[int(x,16) for x in row.split()];fir_in.append(complex(signed_words(real,16),signed_words(imag,16)))
        fir_in=np.array(fir_in);results['fir_input']=error_metrics(fir_in,ofdm);assert results['fir_input']['different']==0,'SSR2 to FIR scalar order'
        coefficients=np.zeros(200,dtype=np.int64);addresses=[]
        for row in checked(f['mif']).read_text().splitlines():
            fields=row.split();addr=int(fields[5]);addresses.append(addr);coefficients[addr]=int(signed_words(int(fields[0],16),32))
        assert sorted(addresses)==list(range(200))
        text=checked(f['coe']).read_text();tokens=re.split('[,;\\s]+',re.split(r'coefdata\s*=',text,flags=re.I)[1]);declared=np.array([float(x) for x in tokens if x]);assert len(declared)==193
        assert np.array_equal(coefficients[:193],np.rint(declared*8192).astype(np.int64)) and not coefficients[193:].any()
        def fir(values):
            zero=np.zeros(len(values)*8,dtype=np.int64);zero[::8]=values.astype(np.int64);mac=np.convolve(zero,coefficients[:193])[:len(zero)]
            assert mac.min()>=-(1<<30) and mac.max()<(1<<30),'FIR declared31-bit accumulator overflow'
            return signed_words(mac>>13,18)
        expected_fir=fir(fir_in.real)+1j*fir(fir_in.imag)
        actual_fir=read_complex_pairs(checked(files['TX_FIR_OUTPUT.tsv']),24,columns=(0,1));actual_fir=signed_words(actual_fir.real.astype(np.int64),18)+1j*signed_words(actual_fir.imag.astype(np.int64),18)
        results['fir_convolution']=error_metrics(actual_fir,expected_fir);assert results['fir_convolution']['different']==0,'FIR193tap interpolation8 integer convolution'
        expected_dac=signed_words(actual_fir.real.astype(np.int64),16)+1j*signed_words(actual_fir.imag.astype(np.int64),16)
        results['dac_cast']=error_metrics(bus('TX_DAC.tsv'),expected_dac);assert results['dac_cast']['different']==0,'FIR output low16 lane cast'
    except BaseException as error:failure=f'{type(error).__name__}: {error}'
    atomic_json(out/'QA.json',dict(status='FAILED_SAVED_TX_NUMERIC_ANALYSIS' if failure else 'PASS_SAVED_TX_IFFT_CP_FIR_EXACT_STAGES_CORE_BOUNDED',failure=failure,method=descriptor(Path(__file__)),input=descriptor(out/'INPUT.json'),metrics=results,fit_or_alignment_search=False,new_xsim_runs=0,new_matlab_runs=0,new_encoder_runs=0,new_decoder_runs=0,new_crc_evaluations=0,hardware_accessed=False,physical_or_rf_qualified=False))
    if failure:raise RuntimeError(failure)
    return descriptor(out/'QA.json')


def run_saved(root,parent_receipt,*,entry,started_ns,expected_mode='tx-chain'):
    from helix_isac.storage import PROJECT
    from helix_isac.checkpoint import source_identity
    from helix_isac.runner import admit,requested_stop
    root=Path(root).resolve();owner=admit(root,entry,started_ns=started_ns);source=source_identity();failure=None;stopped=False;qa=None;pins=[]
    try:
        owner.archive(source);owner.check_stop();owner.progress('SAVED_TX_NUMERIC_ANALYSIS')
        parent=Path(parent_receipt).resolve(strict=True)
        assert parent.name=='RECEIPT.json' and parent.parent.is_relative_to(PROJECT/'results')
        pins.append(descriptor(parent));r=load(checked(pins[-1]));assert r['status']=='PASS' and r['mode']==expected_mode and expected_mode in ['tx-chain','tx72-dsp'] and r['case_index']==0
        stage=PROJECT/'results/tx_chain_validation_001';contracts=[descriptor(stage/name) for name in ['NUMERIC_CONTRACT_001.json','FIR_CONVOLUTION_CONTRACT_001.json','DAC_LAYOUT_CONTRACT_001.json']];pins.extend(contracts)
        qa=analyze(parent.parent,root/'analysis',*contracts)
        for pin in pins:checked(pin)
        assert source_identity()==source
    except BaseException as error:
        failure=f'{type(error).__name__}: {error}';stopped=isinstance(error,(InterruptedError,SystemExit)) and requested_stop(root,owner.epoch)
    finally:
        status='STOPPED_BY_REQUEST' if stopped else 'FAILED' if failure else 'PASS'
        atomic_json(root/'RECEIPT.json',dict(schema='HELIX_SAVED_TX_NUMERIC_V1',status=status,failure=failure,mode='tx72-dsp-analysis' if expected_mode=='tx72-dsp' else 'tx-chain-analysis',source_count=len(source),source_archive=descriptor(root/'SOURCE_ARCHIVE.json') if (root/'SOURCE_ARCHIVE.json').exists() else None,pins=pins,qa=qa or (descriptor(root/'analysis/QA.json') if (root/'analysis/QA.json').exists() else None),new_xsim_runs=0,new_tx_ifft_runs=0,floating_oracle_ifft_symbols=28 if qa else None,new_matlab_runs=0,new_encoder_runs=0,new_decoder_runs=0,new_crc_evaluations=0,original_p3_opened=False,hardware_accessed=False,rf_operations=0,board_commands=0,deployment_operations=0))
        if not failure:
            publication='tx72_dsp_validation_001' if r['mode']=='tx72-dsp' else 'tx_chain_validation_001'
            atomic_json(PROJECT/'results'/publication/'ACCEPTED_NUMERIC.json',dict(receipt=descriptor(root/'RECEIPT.json'),qa=qa))
        owner.finish(status,failure)
        from helix_isac.cli import save_current
        save_current()
    if failure and not stopped:raise RuntimeError(failure)
