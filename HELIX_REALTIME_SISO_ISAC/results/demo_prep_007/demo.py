"""Joint V1 tuned entry (demo_prep_007): demo_prep_005/demo.py with the changes below; 005 is not modified.

Started only by `scripts/demo-day-joint --tuned`; without --tuned demo-day-joint keeps the 12/24 entries.
Changes (each listed in demo.patch against demo_prep_005/demo.py):
  * w1 CRC failure -> window re-decode (joint7.py): up to 3 more windows of the same burst, chosen by DM-RS SNR
    only; events and JOINT_SUMMARY.json keep w1-only and final CRC apart; the consecutive-failure stop counts
    the final result with the same limit (5);
  * session-end durability always on (demo_prep_006 mechanism, loaded from its pinned file): Python fsync only
    for lease/renewal/STOP/authorization during the session, one syncfs at the end, DURABILITY.json;
  * OPENBLAS_NUM_THREADS=1 for this process (RD compute was slowed by the 20-thread BLAS pool);
  * JOINT bursts: RD and the sensing display computed on one worker thread while the decode runs; one event after
    both (joint7.JointProducts7.parallel; --serial-products restores the 005 order);
  * the tuned native (native_tuned, build_native_tuned.py: native_joint2 plus durability.mode). Default
    --native-durability SESSION_END: the native skips the fsync of raw/iq.bin, WINDOWS.json and Grid.index.json of
    SENSE/JOINT bursts, covered by the same session-end syncfs; authorization, RF_RESERVATIONS, BURST.json, USAGE,
    STOP/END and the native receipt keep their immediate fsync. STRICT: every native fsync as native_joint2.
    DURABILITY.json 'native' records the mode, the deferred counts and the immediate native fsync calls.
  * --webcam DEVICE (12/28; webcam.py): a USB webcam on this Host as the camera instead of the phone page; camera_source
    USB_WEBCAM; not with --phone-origin / --producer-jpeg / --fixture. The webcam posts the newest frame to the same
    local /api/camera ingress with the producer's authorization; with --day-recorders the Serve wait (SERVE_READY.json)
    is skipped because no Serve is used. --webcam test-pattern (no device, shim or physical rehearsal of the program)
    uses GStreamer's videotestsrc in place of v4l2src. WEBCAM.json and result['webcam']: capture to display,
    median / p95. Without --webcam nothing changes.
  * --joint-image-wait SECONDS (12/29; only with --webcam and --schedule joint; default 1.5, 0..5): with no new JPEG
    the joint scheduler waits for the next one, up to this long, before the frame101 fallback SENSE; the timer
    restarts after every burst. 0 restores the immediate fallback. Recorded in TDM_CONFIG joint.image_wait_s and
    joint.fallback, and in TDM_RECEIPT joint_image_wait (waits ended by an image / by the limit). tdm, and joint
    without --webcam, are unchanged.

The 005 text follows.

Joint V1 entry: demo_prep_003/demo.py plus --schedule tdm|joint, on native_joint2.

tdm   : 003's schedule (SENSE frame101 x N, then COMM camera TB x 2), on the Joint V1 native
        (demo_prep_005/native_joint) without its 'joint' config block, so role JOINT is refused there.
joint : each burst replays the latest encoded camera JPEG (exactly 1 TB, 1 grid, uploaded once) over the
        N windows; receive ordinal 1 is decoded for the image and all N windows give the RD map, with this
        burst's own grid as the reference. With no new JPEG (none pending, none encoding) a frame101 SENSE
        is sent instead: fallback, marked joint_fallback, not counted in joint statistics.
        With --webcam (12/29) the scheduler first waits for the next JPEG, at most --joint-image-wait seconds
        (default 1.5, 0 = the immediate fallback above), and then applies the same rule; the timer restarts
        after every burst. Native's TDM loop waits for JOB_i without a timeout (tdm_session.hpp run_tdm), so the
        longer gap between bursts reaches no native, firmware or lease time limit (webcam_20261228_001 REPORT).
Both use the same classes (demo_prep_005/joint.py), dashboard (viewer.py) and limits.

RF environment (both schedules): --ota (two VERT2450, its conducted boot gate, standalone questions) or,
without --ota, conducted (DAC -> 10 dB -> ADC, demo-day --day-recorders questions). Both run the same Host
pipeline: OTA demo panels, empty-burst and CRC policies, every burst's 64 windows kept.
Authorization (12/23 decision): --schedule joint asks the questions of joint_authorize.py
(BOARD_AUTH_DRAFT.md section 2) and RF_AUTH.json records joint = P3_JOINT_V1; --schedule tdm calls
scripts/p3-session with its original questions and no joint record. native_joint2 refuses a config and
authorization whose joint records differ (JOINT_AUTH_MISMATCH). Each board run still needs the operator's
own answers in this terminal.
"""
import os
# Tuned (12/25): numpy's OpenBLAS runs one thread in this process. Without it the 20-thread pool made RD compute()
# 360-840 ms instead of 52-58 ms on a 12/24 burst (symbol_quality's 256 complex norms); every earlier loopback and
# benchmark already ran with OPENBLAS_NUM_THREADS=1. Set before numpy is imported. RD arrays are bit-identical.
os.environ['OPENBLAS_NUM_THREADS']='1'
import argparse
import csv
import math
from contextlib import ExitStack
from concurrent.futures import ThreadPoolExecutor
import getpass
import itertools
import os
from pathlib import Path
import runpy
import signal
import sys
import threading
import time
import traceback

# demo_prep_005's modules (base, joint, viewer, ...) are loaded unchanged from their directory.
sys.path.insert(1,str(Path(__file__).resolve().parents[1]/'demo_prep_005'))
from base import D,R,v23
from controller import CameraGate,checked,descriptor,load,atomic_json
from capture import Radio,RollingProducts,InjectionBoard
from comm_group import sync_path
from encoder import Encoder
from lease import Lease,request_stop,now,NS
from role_budget import RoleBudget
from helix_isac.communication.camera import jpeg_capture_profile
from storage import Retention,DiskLimit
from viewer7 import serve
from camera_web import install_ready_endpoint
from producer import send
from helix_isac.storage import atomic_bytes
from audit import stats
from joint import SCHEMA,JointBudget,JointRetention,JointRadio,JointDecoder,JointProducts,JointBoard
import joint_authorize
import json
import webcam
from joint7 import JointRadio7 as JointRadio,JointDecoder7 as JointDecoder,JointProducts7 as JointProducts,JointBoard7,native_durability


class Camera(CameraGate):
    def __init__(self,camera,storage,root,budget,profile):
        super().__init__(camera)
        self.store,self.root=storage,root
        self.budget=budget
        self.profile=profile
        self.phone_source=None
        self.camera.enable_latest(root/'REPLACED.jsonl')
        self.camera.max_frames=2**32-1
        self.camera.max_bytes=2**63-1

    def submit(self,jpeg,**identity):
        identity['received_ns']=now()
        if len(jpeg)>self.profile['max_bytes']:
            raise ValueError('JPEG exceeds session byte limit')
        with self.store.lock:
            # Replacements consume only a short ledger line; charge a block of
            # 256 lines in advance. Recheck full payload space at encoder claim.
            if self.ready.is_set() and self.camera.accepted % 256 == 0:
                try:self.store.admit(256*512)
                except DiskLimit:
                    request_stop(self.root,'DISK_LIMIT');raise OverflowError('session disk limit')
            from_phone=self.phone_source is not None and identity['source_id']==self.phone_source
            if self.ready.is_set() and identity['source_id']!='tdm-file-preview':
                capacity=self.profile['bytes_per_tb']
                count=(len(jpeg)+capacity-1)//capacity
                protected=self.budget.encoding_tbs
                why=self.budget.reason(self.budget.read(),'COMM',count,protected)
                if why:raise OverflowError(why)
            try:
                if from_phone:
                    with self.lock:
                        if (not self.ready.is_set() or now()>=self.deadline or
                                any((self.root/p).exists() for p in ('STOP_REQUEST.json','END.json','p3_run/P3_SESSION_RECEIPT.json'))):
                            raise ValueError('phone camera outside READY')
                        result=self.camera.submit(jpeg,**identity)
                else:
                    result=super().submit(jpeg,**identity)
            except OSError:
                request_stop(self.root,'CAMERA_INGRESS_IO_FAILED')
                raise
            return result

    def take_pending(self):
        with self.store.lock:
            if not self.camera.pending:return None
            count=self.queued_tbs()
            if self.budget.reason(self.budget.read(),'COMM',count,self.budget.encoding_tbs):
                return None
            self.store.admit(3*self.camera.pending[0]['size_bytes']+128*1024)
            frame=self.camera.claim_pending()
            self.budget.encoding_tbs+=count
        try:
            return self.camera.persist_claim(frame)
        except Exception:
            with self.store.lock:self.budget.encoding_tbs-=count
            request_stop(self.root,'CAMERA_PERSIST_FAILED')
            raise

    def queued_tbs(self):
        if not self.camera.pending:return 0
        capacity=self.profile['bytes_per_tb']
        return (self.camera.pending[0]['size_bytes']+capacity-1)//capacity

    def upload_reason(self):
        with self.store.lock:
            return self.budget.reason(self.budget.read(),'COMM',1,self.budget.encoding_tbs)


# OTA demo only (--ota-demo): a CRC failure is DEGRADED and holds the last good JPEG; this many in a row stop it.
CRC_FAILURE_LIMIT=5
JOINT_IMAGE_WAIT_S=1.5   # --webcam joint: longest wait for the next JPEG before the fallback SENSE


class FixtureStream:
    def __init__(self,paths):self.paths=paths
    def __iter__(self):return itertools.cycle(self.paths)
    def __getitem__(self,i):return self.paths[i]


def physical(root,cfg,recorders=None):
    import subprocess
    entry=v23.SUB/'scripts/p3-session'
    b=cfg['limits']
    # joint: the same authorize with the joint questions and record (joint_authorize.py); tdm: p3-session.
    writer=Path(joint_authorize.__file__).resolve() if cfg.get('joint') else entry
    argv=[sys.executable,'-B',writer,'authorize','--output',root/'RF_AUTH.json',
        '--run-id',cfg['run_id'],'--session-id',cfg['session_id'],'--operator',getpass.getuser(),
        '--card-readback',checked(cfg['k1']),'--max-seconds',str(b['seconds']),'--max-grids',str(b['total_grids']),
        '--demo-bounds',str(b['sensing_bursts']),str(b['communication_tbs']),str(b['sensing_copies']),
        '--demo-extension-seconds',str(cfg['extension_seconds'])]
    if cfg['mode']=='PHYSICAL_OTA':
        argv.extend(['--ota-boot-gate',checked(cfg['boot_gate'])])
        if cfg.get('ota_geometry'):argv.extend(['--ota-geometry',cfg['ota_geometry']])
    if recorders:argv.extend(['--day-recorders',recorders])
    if cfg.get('joint'):argv.append('--joint')
    with subprocess.Popen(argv) as prompt:
        while prompt.poll() is None:
            if (root/'STOP_REQUEST.json').exists():
                prompt.terminate()
                raise InterruptedError('STOP during initial authorization')
            time.sleep(.05)
        if prompt.returncode:
            raise InterruptedError('initial authorization declined or incomplete')
    if (root/'STOP_REQUEST.json').exists():raise InterruptedError('STOP before preflight')
    problems=runpy.run_path(str(entry))['preflight_host']()
    if problems:raise RuntimeError(', '.join(problems))
    return root/'RF_AUTH.json'


def retain(store,receipt,event,job):
    folder=receipt.parent
    paths=[folder/'raw/iq.bin']
    role=event['role']
    frame=event.get('frame_id')
    if role in ('SENSE','JOINT'):
        for p in (store.root/'maps'/event['name']).glob('*.npy'):
            store.display(p.name,p);paths.append(p)
    if role in ('COMM','JOINT'):
        if event.get('decoder_proof'):paths.append(Path(event['decoder_proof']['path']))
        if event.get('delivery')=='FRAME_COMPLETE':
            p=Path(event['frame']['path']);store.display('jpeg',p);paths.append(p)
        info=load(job)
        source=load(Path(info['job']['frame']['receipt']['path']))
        paths.extend(Path(pin['path']) for pin in [source['jpeg'],*source['transport_blocks'],*info['job']['waveforms']])
        paths.extend(Path(p['path']) for p in load(Path(info['admission']['path']))['inputs'])
        rows=load(folder/'Grid.index.json')['rows']
        if len(rows)==2 or role=='JOINT' and len(rows)>=2 and event.get('crc') is not None:
            paths.append(store.root/'decoder/w1_cache'/(rows[1]['raw']['sha256']+'.bin'))
        # Re-decode attempts (joint7): their cached windows and decoder proofs are charged with the burst.
        for attempt in (event.get('redecode') or {}).get('attempts',[])[1:]:
            paths.append(store.root/'decoder/w1_cache'/(rows[attempt['position']]['raw']['sha256']+'.bin'))
            paths.append(Path(attempt['proof']))
    store.capture(role,event['name'],paths,frame)


def summarize(root,products,result):
    events=products.publications if products else []
    atomic_json(root/'PUBLICATIONS.json',dict(clock='CLOCK_MONOTONIC',events=events))
    comm=[e for e in events if e['role'] in ('COMM','JOINT')]
    ingress={}
    for path in (root/'ingress/camera').glob('*/*/FRAME.json'):
        record=load(path)
        ingress[record['frame_id']]=record
    successful=[]
    ages=[]
    missing=[]
    for publication in comm:
        event=load(root/'events'/f"{publication['number']:04d}.json")
        if event.get('delivery')!='FRAME_COMPLETE':continue
        successful.append(publication)
        record=ingress.get(event['frame_id'])
        if record and record['jpeg_sha256']==event['frame']['sha256']:
            ages.append((publication['published_ns']-record['host_received_monotonic_ns'])/NS)
        else:
            missing.append(event['frame_id'])
    def intervals(rows):return [(b['published_ns']-a['published_ns'])/NS for a,b in zip(rows[1:],rows[2:])]
    times=intervals(comm)
    periods=intervals(successful)
    atomic_json(root/'TIMING.json',dict(method='002c/audit.py adjacent COMM from publication 2 to 3',
        cycle_s=stats(times),intervals_s=times,max_s=max(times,default=None),over_2s=sum(t>2 for t in times),
        jpeg_interval_s=stats(periods),jpeg_intervals_s=periods,
        jpeg_ingress_to_publication_s=ages,age_unmatched_frame_ids=missing))
    result.update(events=len(events),degraded=sum(e['state']=='DEGRADED' for e in events),
                  jpeg_frames=len(successful),rd_maps=products.maps if products else 0)
    measured={}
    for item in events:
        if item['role'] in ('COMM','SENSE','JOINT'):
            row=load(root/'events'/f"{item['number']:04d}.json")['polarity']
            measured[row['burst']]=row
    rows=[]
    ledger=root/'RF_RESERVATIONS.tsv'
    if ledger.exists():
        with ledger.open() as stream:
            for entry in csv.DictReader(stream,delimiter='\t'):
                burst,n=int(entry['burst']),int(entry['copies'])
                rows.append(measured.get(burst,dict(burst=burst,role=entry['role'],windows=n,
                    positive=0,negative=0,undetermined=n,quality='NO_PUBLISHED_MEASUREMENT',
                    reference_seq=None,signed_mask=None)))
    result['polarity_bursts']=rows
    result['joint']=joint_summary(root,events,result)


def joint_summary(root,events,result):
    """Image interval and RD rate, per schedule, from the publication clock. JOINT statistics exclude
    fallback SENSE bursts; their share is listed (decision 1)."""
    rows=[load(root/'events'/f"{e['number']:04d}.json") for e in events]
    pub={e['number']:e['published_ns'] for e in events}
    images=[r for r in rows if r.get('delivery')=='FRAME_COMPLETE']
    maps=[r for r in rows if r['role'] in ('SENSE','JOINT') and r.get('rd_source') and r['rd_source']['event']==r['number']]
    def gaps(sel):
        t=[pub[r['number']] for r in sel]
        return [(b-a)/NS for a,b in zip(t,t[1:])]
    joint=[r for r in rows if r['role']=='JOINT']
    fallback=[r for r in rows if r['role']=='SENSE' and r.get('joint_fallback')]
    span=(max(pub.values())-min(pub.values()))/NS if len(pub)>1 else None
    def count(sel,key,value):return sum(r.get(key)==value for r in sel)
    out=dict(schema=SCHEMA+'_SUMMARY',schedule=load(root/'TDM_CONFIG.json').get('schedule','tdm'),
        clock='published_ns of PUBLICATIONS.json (CLOCK_MONOTONIC)',
        image_interval_s=stats(gaps(images)),image_intervals_s=gaps(images),images=len(images),
        rd_interval_s=stats(gaps(maps)),rd_maps=len(maps),publication_span_s=span,
        rd_rate_hz=(len(maps)-1)/span if span and len(maps)>1 else None,
        image_rate_hz=(len(images)-1)/span if span and len(images)>1 else None,
        joint=dict(bursts=len(joint),tbs=len(joint),grids=sum(int(r['aperture']) for r in joint),
                   crc_pass=count(joint,'comm_state','CRC_PASS'),crc_fail=count(joint,'comm_state','CRC_FAIL'),
                   no_w1=count(joint,'comm_state','NO_W1'),empty=count(joint,'comm_state','EMPTY'),
                   rd_complete=count(joint,'rd_state','COMPLETE'),rd_degraded=count(joint,'rd_state','DEGRADED'),
                   same_burst_frames=sum(1 for r in joint if r.get('delivery')=='FRAME_COMPLETE' and r.get('same_burst'))),
        fallback_sense=dict(bursts=len(fallback),share=len(fallback)/(len(joint)+len(fallback)) if joint or fallback else None,
                            reasons={k:sum(r['joint_fallback']['reason']==k for r in fallback)
                                     for k in sorted({r['joint_fallback']['reason'] for r in fallback})}),
        sense=sum(r['role']=='SENSE' and not r.get('joint_fallback') for r in rows),
        comm=sum(r['role']=='COMM' for r in rows),
        direct_path_raw_bins=sorted({r['direct_path']['raw_bin'] for r in rows if r.get('direct_path') and r['direct_path']['raw_bin'] is not None}),
        native_usage=result.get('usage'),native_joint=None,crc_split=crc_split(joint))
    term=root/'p3_run/P3_SESSION_RECEIPT.json'
    if term.is_file():out['native_joint']=load(term).get('joint')
    atomic_json(root/'JOINT_SUMMARY.json',out)
    return dict(schedule=out['schedule'],bursts=len(joint),fallback=len(fallback),images=len(images),rd_maps=len(maps))


def crc_split(joint):
    """JOINT CRC with w1 only and with re-decode (joint7), kept apart; decode_window counts the final verdict's window."""
    decoded=[r for r in joint if r.get('crc') is not None]
    w1=[r for r in decoded if 'crc_w1' in r]
    hist={}
    for r in decoded:
        if r.get('crc'):hist[str(r.get('decode_window',1))]=hist.get(str(r.get('decode_window',1)),0)+1
    def streak(values):
        best=run=0
        for ok in values:
            run=0 if ok else run+1;best=max(best,run)
        return best
    return dict(w1_only=dict(decoded=len(w1),passed=sum(bool(r['crc_w1']) for r in w1),failed=sum(not r['crc_w1'] for r in w1),
                             max_consecutive_failures=streak([r['crc_w1'] for r in w1])),
                with_redecode=dict(decoded=len(decoded),passed=sum(bool(r['crc']) for r in decoded),
                                   failed=sum(not r['crc'] for r in decoded),
                                   max_consecutive_failures=streak([r['crc'] for r in decoded])),
                redecoded=sum('redecode' in r for r in decoded),
                recovered=sum(bool((r.get('redecode') or {}).get('recovered')) for r in decoded),
                extra_ms=[r['redecode']['extra_ms'] for r in decoded if 'redecode' in r],
                decode_window_of_passes=hist,stop_rule='consecutive final failures, limit unchanged')


def run(a):
    root=a.output.resolve()
    if not root.is_relative_to(R) or root==R or not 1<=a.seconds<=900 or not 1<=a.extend<=300 or a.keep<1 or a.disk_mib<1:
        raise ValueError('fresh results path, initial 1..900 s, renewal 1..300 s, positive retention and disk budget')
    if a.sense_every < 1 or not math.isfinite(a.upload_period) or a.upload_period < .05:
        raise ValueError('sense-every must be positive and upload-period at least 0.05 s')
    if a.polarity_correct:raise ValueError('demo_prep_005 publishes the uncorrected RD only')
    if a.ota and (a.day_recorders or a.polarity_correct):
        raise ValueError('standalone OTA uses the antenna questionnaire and uncorrected RD')
    if a.ota_geometry is not None and not a.ota:
        raise ValueError('--ota-geometry is only for --ota')
    if a.ota_demo and (not a.ota or not a.ota_geometry or not 1<=a.empty_burst_limit<=1000):
        raise ValueError('--ota-demo requires --ota, --ota-geometry and an empty-burst limit 1..1000')
    if a.image!='P3PDUA_A2' or (a.ota and not a.ota_demo):
        raise ValueError('demo_prep_005 runs the A2 demo native: --image P3PDUA_A2, and with --ota also --ota-demo --ota-geometry')
    if not 1<=a.empty_burst_limit<=1000:raise ValueError('--empty-burst-limit 1..1000')
    if a.schedule=='joint' and (a.windows!=64 or a.jpeg_tbs!=1 or a.sense_every!=1):
        raise ValueError('joint: --windows 64, --jpeg-tbs 1 (one TB per burst), --sense-every 1')
    if (a.corrupt_w1 or a.corrupt_all or a.drop_window or a.drop_from or a.shim_authorization) and a.boot_dir is not None:
        raise ValueError('burst injections and --shim-authorization are shim only')
    if not (math.isfinite(a.producer_period) and .055<=a.producer_period<=60):
        raise ValueError('--producer-period 0.055..60 s')
    real=a.boot_dir is not None
    physical_mode='PHYSICAL_OTA' if a.ota else 'PHYSICAL_CONDUCTED'
    if real and (a.fixture or a.drop_seq or a.extra_burst or a.fault_burst or a.empty_burst or a.corrupt_w1 or a.corrupt_all or a.drop_window
                 or a.drop_from or a.shim_authorization or not sys.stdin.isatty()):
        raise ValueError('physical mode requires a terminal and live camera, without shim injection')
    if a.fixture and a.producer_jpeg:raise ValueError('select one HTTP producer input list')
    if a.webcam is not None:
        if a.phone_origin or a.producer_jpeg or a.fixture:
            raise ValueError('--webcam replaces the phone and file producers: not with --phone-origin, --producer-jpeg or --fixture')
        if not webcam.gst_binary():raise ValueError('--webcam needs gst-launch-1.0 (GStreamer)')
        if a.webcam==webcam.TEST_PATTERN and a.boot_dir is not None:
            raise ValueError('--webcam test-pattern is for the shim only; physical sessions need the webcam device')
        if a.webcam_test_presence is not None and (a.webcam!=webcam.TEST_PATTERN or a.boot_dir is not None):
            raise ValueError('--webcam-test-presence is shim only, with --webcam test-pattern')
        why=webcam.check_device(a.webcam,a.webcam_test_presence)
        if why:raise ValueError(f'--webcam {a.webcam}: {why}')
    if a.joint_image_wait is not None and (a.webcam is None or a.schedule!='joint'):
        raise ValueError('--joint-image-wait is only for --webcam with --schedule joint')
    if a.webcam is not None and a.schedule=='joint':
        if a.joint_image_wait is None:a.joint_image_wait=JOINT_IMAGE_WAIT_S
        if not (math.isfinite(a.joint_image_wait) and 0<=a.joint_image_wait<=5):
            raise ValueError('--joint-image-wait 0..5 s')
    files=a.producer_jpeg or a.fixture
    if files and any(not path.is_file() for path in files):raise ValueError('producer JPEG missing')
    logs=list(a.evidence_log)
    if real:
        logs.extend(p for p in (a.boot_dir/'session.pcap',a.boot_dir/'uart.tsv') if p.is_file())
    cfg=dict(schema='P3_TDM_HOST_V2',version=3,mode=physical_mode if real else 'OFFLINE_SHIM',
        run_id='TDM3_'+str(time.time_ns()),limits=v23.limits(a.seconds,a.seconds,a.windows,(a.windows+2)*a.seconds,a.seconds),
        sense_every=a.sense_every,upload_period_s=a.upload_period,camera_profile=jpeg_capture_profile(a.jpeg_tbs),
        extension_seconds=a.extend,waveform=descriptor(v23.rd.historical_tx()),polarity_enabled=a.polarity_correct,
        camera_source='LOCAL_HTTP_FILE_PRODUCER' if files else 'EXTERNAL_CAMERA_HTTP',
        charged_external_logs=sorted(set(str(p.resolve(strict=True)) for p in logs)),
        comm_persistence='P3_COMM_GROUP_V1',storage_format='P3_IQ_PACK_V1',keep=a.keep,cap_bytes=a.disk_mib*1024**2,
        build=descriptor(D/('native_ota' if a.ota else 'native_final')/'BUILD_RECEIPT.json'))
    if a.image=='P3PDUA_A2':
        # A2 OTA native: results/a2_host_001/ota (native_ota sources + the A2 edits, a2_native.py tdm --ota).
        cfg.update(image=a.image,build=descriptor(R/('a2_host_001/ota' if a.ota else 'a2_host_001/tdm')/'BUILD_RECEIPT.json'))
    # Both RF environments keep every burst (64 windows) and show the OTA demo panels.
    cfg.update(rf_setup='VERT2450_OTA' if a.ota else 'CONDUCTED_10DB',sense_retention='ALL',dashboard='OTA_PANELS')
    if a.ota_geometry is not None:cfg.update(ota_geometry=a.ota_geometry)
    # The OTA demo policies (empty bursts, CRC hold) in both RF environments.
    cfg.update(ota_demo=dict(schema='P3_OTA_DEMO_V1',empty_burst_max_consecutive=a.empty_burst_limit),
               crc_policy=dict(schema='P3_OTA_DEMO_CRC_V1',max_consecutive=CRC_FAILURE_LIMIT))
    # Joint V1: one native for both schedules and both RF environments (build_native_joint2.py:
    # native_a2 plus role JOINT, the authorization binding and PHYSICAL_CONDUCTED).
    cfg.update(build=descriptor(R/'demo_prep_005/native_joint2/BUILD_RECEIPT.json'),schedule=a.schedule,
               producer_period_s=a.producer_period)
    # Tuned: the same native plus durability.mode (build_native_tuned.py; native_tuned.patch is the whole diff).
    cfg.update(build=descriptor(R/'demo_prep_007/native_tuned/BUILD_RECEIPT.json'),
               durability=dict(schema='P3_NATIVE_DURABILITY_V1',mode=a.native_durability),
               host_tuning=dict(openblas_num_threads=os.environ.get('OPENBLAS_NUM_THREADS'),
                                joint_products='SERIAL' if a.serial_products else 'PARALLEL'))
    if a.shim_authorization:cfg.update(shim_authorization=descriptor(a.shim_authorization.resolve(strict=True)))
    if a.schedule=='joint':
        cfg.update(joint=dict(schema=SCHEMA,tbs_per_burst=1,replays=a.windows,decode_receive_ordinal=1,
                              fallback='FRAME101_SENSE_WHEN_NO_NEW_JPEG',
                              counting='1 JOINT = 1 SENSE + 1 COMM + sensing_copies grids'))
    if real:
        gate_path=a.boot_dir/'BOOT_GATE/BOOT_GATE.json'; k1=a.boot_dir/'put_K1.json'; proof=load(gate_path)
        if (proof['verdict']!='PASS' or proof['image'] not in (('P3PDU','P3PDUA') if a.image=='P3PDUA' else (a.image,)) or
                proof['boot_sha256']!=load(k1)['boot_sha256']):raise ValueError('current boot gate/K1 mismatch')
        checked(proof['receipt'])
        cfg.update(boot_gate=descriptor(gate_path),k1=descriptor(k1),boot_sha256=proof['boot_sha256'],session_id=proof['session'])
    if a.phone_origin:
        cfg.update(phone_origin=a.phone_origin,camera_source='LOCAL_FILE_AND_PHONE_HTTPS' if files else 'PHONE_HTTPS')
    if a.webcam is not None and a.schedule=='joint':
        # Webcam joint: wait for the next JPEG before the fallback SENSE (native ignores these two keys).
        cfg['joint'].update(fallback='FRAME101_SENSE_AFTER_IMAGE_WAIT' if a.joint_image_wait else
                            'FRAME101_SENSE_WHEN_NO_NEW_JPEG',image_wait_s=a.joint_image_wait)
    if a.webcam is not None:
        cfg.update(camera_source='USB_WEBCAM',webcam=webcam.describe(a.webcam,cfg['camera_profile'],a.upload_period,
                                                                    a.webcam_test_presence))
    root.mkdir(exist_ok=False)
    config=root/'TDM_CONFIG.json';atomic_json(config,cfg)
    began=now()
    result=dict(mode=cfg['mode'],run_id=cfg['run_id'],status='STARTING',started_ns=began,
                polarity_enabled=cfg['polarity_enabled'])
    store=JointRetention(root,a.keep,cfg['cap_bytes'],cfg['charged_external_logs'],keep_all_sense=True)
    radio=products=lease=gate=None
    cam=None
    image_wait_ns=int(a.joint_image_wait*NS) if a.joint_image_wait else 0
    waits=[]                 # --webcam joint: (seconds waited, 'IMAGE' | 'TIMEOUT')
    previous=signal.signal(signal.SIGINT,lambda *_:request_stop(root,'CTRL_C'))
    def stopping():return (root/'STOP_REQUEST.json').exists()
    try:
        with ExitStack() as stack:
            store.admit()
            timing=stack.enter_context(v23.Telemetry(root))
            # V3 seals more independent inodes per camera generation. Submitting their
            # fsyncs together lets the filesystem service one journal commit.
            timing.sync_workers=32
            stack.callback(store.close)
            for folder in ('retired','maps'):(root/folder).mkdir()
            sync_path(root)
            http=serve(root,a.port);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start()
            stack.callback(http.server_close);stack.callback(http.shutdown)
            atomic_json(root/'DASHBOARD.json',dict(origin=f'http://127.0.0.1:{http.server_port}'))
            service=v23.DashboardService(root/'ingress',mode=v23.P3_SESSION,session_id=cfg['run_id'])
            stack.callback(service.close)
            service.pipeline.camera.connect_p3(cfg['mode'])
            budget=JointBudget(root,cfg['limits'])
            gate=Camera(service.pipeline.camera,store,root,budget,cfg['camera_profile'])
            gate.upload_period_s=a.upload_period
            service.pipeline.camera=gate;install_ready_endpoint(service,gate);service.start()
            print(f"Dashboard http://127.0.0.1:{http.server_port}  相機 {service.origin}",flush=True)
            if a.webcam is not None:
                # Capture starts now (warm while the encoder and decoder start); posts begin at CAMERA_READY.json.
                cam=webcam.Webcam(root,a.webcam,a.upload_period,cfg['camera_profile'],a.webcam_test_presence).start()
                stack.callback(cam.close)
                print(f"{webcam.SOURCE_TEXT}  {a.webcam}",flush=True)
            phone=None
            if a.phone_origin:
                from helix_isac.backend.phone import PhoneCamera
                phone=stack.enter_context(PhoneCamera(root,gate,a.phone_origin,service.origin,a.phone_port))
                gate.phone_source=phone.source
                if not a.day_recorders:http.phone=phone
                print(f"手機 {phone.origin}/  請在本機 dashboard 掃 QR 或查看備用碼",flush=True)
            feeder_errors=[]
            if files:
                def feed():
                    try:send(root,FixtureStream(files),True,a.producer_period)
                    except Exception as exc:
                        if not stopping() and not (root/'END.json').exists() and (lease is None or now()<lease.deadline):
                            feeder_errors.append(str(exc));request_stop(root,'FIXTURE_PRODUCER_ERROR')
                producer=threading.Thread(target=feed,daemon=True);producer.start()
            enc=Encoder(root/'encoder',v23.PROFILE,on_admitted=phone.encoder_admitted if phone else None);stack.callback(enc.close)
            dec=JointDecoder(config,root/'decoder',timing);stack.callback(dec.close)
            # The rolling decoder still checks its ACK deadline, ABORT, slot owner and release.
            worker=dec.worker.read_text()
            anchor='worker_deadline=worker_started_ns+int64(worker_timeout*1e9);'
            if worker.count(anchor)!=1:raise ValueError('decoder idle deadline source')
            atomic_bytes(dec.worker,worker.replace(anchor,"worker_deadline=intmax('int64');").encode())
            identity=load(dec.root/'SOURCE_IDENTITY.json');identity['worker']=descriptor(dec.worker)
            atomic_json(dec.root/'SOURCE_IDENTITY.json',identity)
            with ThreadPoolExecutor(2) as pool:
                warming=[pool.submit(owner.start) for owner in (enc,dec)]
                for future in warming:future.result()
            if stopping():raise InterruptedError('STOP before authorization')
            if a.day_recorders:
                manifest=a.day_recorders.resolve(strict=True)
                if real and manifest!=a.boot_dir.resolve()/'RECORDERS.json':raise ValueError('recorder boot mismatch')
                limit=now()+60*NS
                ready_path=manifest.parent/'SERVE_READY.json'
                # --webcam: no Serve is added for this run, so there is nothing to wait for.
                while a.webcam is None and not ready_path.is_file():
                    if stopping():raise InterruptedError('STOP before Serve')
                    if now()>limit:raise TimeoutError('Serve not verified')
                    time.sleep(.05)
                if a.webcam is None:
                    served=load(ready_path)
                    if served['run_id']!=cfg['run_id'] or served['mode']!=cfg['mode']:raise ValueError('Serve run mismatch')
                http.phone=phone
                if not real:
                    from helix_isac.capture.p3.day_precheck import four_answers
                    b=cfg['limits']
                    if cfg.get('joint'):
                        budget_text='預演：'+joint_authorize.finite_replay(b['sensing_bursts'],b['sensing_copies'],
                            b['communication_tbs'],b['total_grids'],b['seconds'],'零 RF（OFFLINE_SHIM）')
                        renewal_text=joint_authorize.terminal_renewal(b['seconds'],a.extend,b['sensing_copies'])
                    else:
                        budget_text=f'預演 {a.seconds} 秒，SENSE/COMM {a.seconds}/{a.seconds}，{b["total_grids"]} grids'
                        renewal_text=f'續期每次另答 yes，增加 {a.extend} 秒'
                    four_answers(manifest,root/'PRECHECK.json','V3',cfg['run_id'],load(manifest)['session_id'],
                                 cfg['mode'],budget_text,renewal_text)
            auth=physical(root,cfg,a.day_recorders) if real else None
            deadline=load(auth)['deadline_ns'] if auth else now()+a.seconds*NS
            (root/'authorizations').mkdir()
            atomic_json(root/'authorizations/initial.json',dict(run_id=cfg['run_id'],mode=cfg['mode'],
                deadline_ns=deadline,seconds=a.seconds,extension_seconds=a.extend,limits=cfg['limits'],
                authorization=descriptor(auth) if auth else None))
            board=None if real else stack.enter_context(JointBoard7(root,a.drop_seq,a.extra_burst,a.fault_burst,a.empty_burst,a.corrupt_w1,a.drop_window,a.drop_from,a.corrupt_all))
            radio=JointRadio(root,cfg,deadline,auth,board);stack.callback(radio.close)
            lease=Lease(root,cfg,deadline,radio.sha,a.extend,gate).start();stack.callback(lease.close)
            enc.lease_deadline_ns=lambda:lease.deadline
            JointProducts.parallel=not a.serial_products
            products=JointProducts(root,config,dec,began,timing)
            products.measure_signs=False
            products.ota_demo=True
            products.crc_limit=cfg['crc_policy']['max_consecutive']
            gate.activate(root/'CAMERA_READY.json',dict(run_id=cfg['run_id'],issued_ns=now(),deadline_ns=deadline,
                                                      renewable=True,camera_profile=cfg['camera_profile']))
            camera_pool=stack.enter_context(ThreadPoolExecutor(max_workers=1,thread_name_prefix='camera-encode'))
            def prepare_camera(cycle,burst):
                timing.cycle=cycle
                timing.burst=burst
                with timing.phase('encoder.overlapped_handoff'):
                    # MATLAB can consume the atomic IPC handoff while these pinned files
                    # flush. The future releases the RF job only after every inode is synced.
                    started=now()
                    with timing.batch('encoder','taken','encode_times'):
                        result=v23.encode(gate,enc,None,cycle-1,root,timing,cfg['run_id'])
                    if not isinstance(result,str):encode_log[str(result[0])]=dict(start_ns=started,end_ns=now())
                    return result
            encode_log={}
            prepared=None
            next_sense=None
            def start_encoder(cycle, burst):
                nonlocal prepared
                with store.lock:
                    if prepared is not None or not gate.camera.pending:
                        return
                    count=gate.queued_tbs()
                    if budget.reason(budget.read(),'COMM',count,budget.encoding_tbs):
                        return
                    prepared=camera_pool.submit(prepare_camera,cycle,burst)

            def capture(role,wave,cycle,job=None,txn=None,fallback=None):
                nonlocal next_sense
                store.admit()
                binding=dict(encoded=descriptor(job),chunk=txn['chunk_index']) if job else {}
                timing.burst=radio.index+1
                with timing.phase(role+'.native_handoff'):
                    with store.lock:
                        state=budget.read()
                        protected=gate.queued_tbs()+budget.encoding_tbs if role=='SENSE' else 0
                        if role=='JOINT':protected=max(0,budget.encoding_tbs-1)
                        reason=budget.reason(state,role,protected_tbs=protected)
                        if reason:
                            budget.note('dispatch_'+role,reason,state)
                            return None
                        if role=='SENSE' and next_sense and next_sense['index']==radio.index+1:
                            request=next_sense
                        else:
                            request=radio.prepare_job(radio.index+1,role,wave,**binding)
                        next_sense=None
                        path=radio.submit(request)
                        submitted=now()
                        if role=='JOINT':
                            # Decision 3: one JOINT is charged as one SENSE and one COMM.
                            budget.issued['SENSE']+=1;budget.issued['COMM']+=1;budget.joints+=1
                        else:budget.issued[role]+=1
                        if role in ('COMM','JOINT'):budget.encoding_tbs-=1
                    # Native admits one ordinal at a time. Keep the camera worker
                    # available and observe STOP/deadline while that ordinal is open.
                    while not radio.poll_receipt(path):
                        state=budget.read()
                        why=budget.native_wait(state,radio.index+1,role)
                        if why:
                            budget.note('native_wait_'+role,why,state,radio.index+1)
                        if stopping():
                            gate.ready.clear()
                            budget.note('stop_pending_'+role,'SESSION_STOPPED',state,radio.index+1)
                        elif not state['ended'] and now()<state['deadline']:
                            # SENSE has one immutable waveform. Prepare its next ordinal in
                            # memory, keeping dispatch behind the outstanding COMM/CRC result.
                            if role=='COMM' and next_sense is None:
                                with store.lock:
                                    held=gate.queued_tbs()+budget.encoding_tbs
                                    sense_blocked=budget.reason(state,'SENSE',protected_tbs=held)
                                    if not sense_blocked:
                                        next_sense=radio.prepare_job(radio.index+2,'SENSE',cfg['waveform'])
                                    if why:budget.note('next_SENSE',sense_blocked or 'PREPARED',state,radio.index+2)
                            start_encoder(cycle+(role=='COMM' or a.schedule=='joint'),radio.index+2)
                        time.sleep(.01)
                store.barrier()
                products.hint=dict(job_submit_ns=submitted,encode=encode_log.pop(str(job),None) if job else None,
                                   fallback=fallback,cycle=cycle)
                products.publish(path,txn)
                event=load(root/'LATEST.json')
                retain(store,path,event,job)
                return event

            i=0
            camera_jobs=0
            waiting=[None]
            def joint_cycle():
                """One burst. JOINT when an encoded JPEG is ready or encoding (waits for it); a frame101 SENSE
                fallback only when there is no new JPEG at all (decision 1)."""
                nonlocal i,prepared,camera_jobs
                with store.lock:
                    state=budget.read()
                    sense_reason=budget.reason(state,'SENSE',protected_tbs=budget.encoding_tbs+gate.queued_tbs())
                    joint_reason=budget.reason(state,'JOINT',protected_tbs=max(0,budget.encoding_tbs-1))
                    if sense_reason:budget.note('SENSE',sense_reason,state)
                    if joint_reason:budget.note('JOINT',joint_reason,state)
                    pending_tbs=gate.queued_tbs()
                    camera_pending=pending_tbs and not budget.reason(state,'COMM',pending_tbs,budget.encoding_tbs)
                if sense_reason and (joint_reason or (prepared is None and not camera_pending)):
                    time.sleep(.025)
                    return
                if image_wait_ns:
                    # --webcam: no new JPEG yet. Return to the loop (STOP, Ctrl-C, native exit at the deadline or
                    # on FAULT end it) every 5 ms until one arrives or the wait expires; the timer restarts
                    # after every burst. Then the existing rule applies (JOINT, or the fallback SENSE).
                    t=now()
                    if prepared is None and not camera_pending:
                        if waiting[0] is None:waiting[0]=t
                        if t-waiting[0]<image_wait_ns:
                            time.sleep(.005)
                            return
                        waits.append(((t-waiting[0])/NS,'TIMEOUT'))
                    elif waiting[0] is not None:waits.append(((t-waiting[0])/NS,'IMAGE'))
                    waiting[0]=None
                i+=1
                timing.cycle=i
                with timing.phase('cycle'):
                    start_encoder(i,radio.index+1)
                    if prepared is None:
                        if not sense_reason:capture('SENSE',cfg['waveform'],i,
                                                    fallback='CAMERA_NOT_ADMITTED' if gate.camera.pending else 'NO_NEW_JPEG')
                        return
                    with timing.phase('encoder.join'):
                        encoded=prepared.result()
                        prepared=None
                    if isinstance(encoded,str):
                        products.event(dict(role='CAMERA',name=f'CAM_{i:04d}',state=encoded),now())
                        if enc.rejected:
                            skipped=load(enc.rejected)
                            with store.lock:budget.encoding_tbs-=len(skipped['transport_blocks'])
                            store.retire('encoder_hold_'+str(skipped['frame_id']),[
                                Path(pin['path']) for pin in [skipped['jpeg'],*skipped['transport_blocks']]])
                            enc.rejected=None
                        return
                    job,txns=encoded
                    if len(txns)!=1:raise ValueError('joint burst carries exactly one TB')
                    camera_jobs+=1
                    if stopping():return
                    event=capture('JOINT',txns[0]['tx_waveform'],i,job,txns[0])
                    if event is None:
                        with store.lock:budget.encoding_tbs-=1
            try:
                while a.schedule=='joint' and not stopping() and radio.proc.poll() is None:
                    joint_cycle()
                while a.schedule=='tdm' and not stopping() and radio.proc.poll() is None:
                    with store.lock:
                        state=budget.read()
                        sense_reason=budget.reason(state,'SENSE',protected_tbs=budget.encoding_tbs+gate.queued_tbs())
                        if sense_reason:budget.note('SENSE',sense_reason,state)
                        comm_reason=budget.reason(state,'COMM')
                        if comm_reason:budget.note('COMM',comm_reason,state)
                        pending_tbs=gate.queued_tbs()
                        camera_pending=pending_tbs and not budget.reason(state,'COMM',pending_tbs,budget.encoding_tbs)
                    if sense_reason and prepared is None and (comm_reason or not camera_pending):
                        time.sleep(.025)
                        continue
                    i+=1
                    timing.cycle=i
                    with timing.phase('cycle'):
                        do_sense = not sense_reason and (
                            (prepared is None and not camera_pending) or camera_jobs % a.sense_every == 0)
                        start_encoder(i,radio.index+(2 if do_sense else 1))
                        sensed=None
                        if do_sense:
                            sensed=capture('SENSE',cfg['waveform'],i)
                        if stopping() or radio.proc.poll() is not None:break
                        start_encoder(i,radio.index+1)
                        if prepared is None:
                            if sensed:
                                products.event(dict(role='CAMERA',name=f'CAM_{i:04d}',state=comm_reason or 'NO_INPUT_HOLD'),now())
                            continue
                        with timing.phase('encoder.join'):
                            encoded=prepared.result()
                            prepared=None
                        if isinstance(encoded,str):
                            products.event(dict(role='CAMERA',name=f'CAM_{i:04d}',state=encoded),now())
                            if enc.rejected:
                                skipped=load(enc.rejected)
                                with store.lock:budget.encoding_tbs-=len(skipped['transport_blocks'])
                                store.retire('encoder_hold_'+str(skipped['frame_id']),[
                                    Path(pin['path']) for pin in [skipped['jpeg'],*skipped['transport_blocks']]])
                                enc.rejected=None
                            continue
                        job,txns=encoded
                        camera_jobs+=1
                        for offset,txn in enumerate(txns):
                            if stopping():break
                            event=capture('COMM',txn['tx_waveform'],i,job,txn)
                            if event is None or event['state']=='DEGRADED':
                                with store.lock:budget.encoding_tbs-=len(txns)-offset-int(event is not None)
                                break
            except v23.NativeEnded:pass
            except InterruptedError as exc:
                # The worker can observe an operator STOP or the acknowledged
                # lease deadline before the scheduler sees native's terminal receipt.
                if not stopping() and now()<lease.deadline:
                    request_stop(root,'CONTROLLER_STOP')
                    raise RuntimeError('unexpected I/O interruption') from exc
            except DiskLimit:
                request_stop(root,'DISK_LIMIT')
                raise
            except Exception:
                request_stop(root,'CONTROLLER_STOP')
                raise
            finally:
                with gate.lock:gate.ready.clear()
            radio.end()
            if radio.proc.wait(timeout=40):raise RuntimeError('native fault')
            if lease.error or feeder_errors:raise RuntimeError(lease.error or feeder_errors[0])
            dec.finish()
            result['status']='COMPLETE'
    except DiskLimit as exc:
        request_stop(root,'DISK_LIMIT');result.update(status='STOPPED',detail=str(exc))
    except InterruptedError as exc:result.update(status='STOPPED',detail=str(exc))
    except BaseException as exc:
        result.update(status='FAULT',first_error=f'{type(exc).__name__}: {exc}',traceback=traceback.format_exc())
    finally:
        signal.signal(signal.SIGINT,previous)
        term=root/'p3_run/P3_SESSION_RECEIPT.json'
        marker=root/'STOP_REQUEST.json'
        reason=load(marker).get('reason','OPERATOR_STOP') if marker.is_file() and marker.stat().st_size else None
        if term.is_file():
            r=load(term);result.update(native=descriptor(term),usage=r['usage'],rx_enabled_after=r['rx_enabled_after'])
            if r['status']=='FAULT':result.update(status='FAULT',first_error=r['first_error'] or r['cleanup_error'])
            reason=reason or r['end_reason']
            if 'ota_demo' in r:
                listed=r['ota_demo'].get('empty_bursts') or []
                result['ota_demo']=dict(r['ota_demo'],empty_bursts=listed if isinstance(listed,list) else [])
        if cfg.get('ota_demo'):
            result.setdefault('ota_demo',dict(cfg['ota_demo'],empty_bursts=[]))
            result['ota_demo'].update(schema=cfg['ota_demo']['schema'],
                published_empty_bursts=products.empty_bursts if products else [],
                crc=dict(products.crc_summary(),failed=products.crc_failures) if products else None)
        if isinstance(result.get('detail'),str) and result['detail'].startswith('DISK_LIMIT'):
            reason='DISK_LIMIT'
        result['end_reason']=result.get('first_error') or reason or result.get('detail','INPUT_END')
        if result['status']=='COMPLETE' and reason not in (None,'INPUT_END'):result['status']='STOPPED'
        result['replaced_before_taken']=gate.camera.dropped if gate else 0
        if gate:
            try:result['pending_at_stop']=gate.camera.finish_latest()
            except OSError as exc:
                result.update(status='FAULT',first_error=str(exc),end_reason='CAMERA_LEDGER_SYNC_FAILED')
        summarize(root,products,result)
        if a.webcam is not None and a.schedule=='joint':
            spent=sorted(w for w,_ in waits)
            result['joint_image_wait']=dict(limit_s=a.joint_image_wait,rule=cfg['joint']['fallback'],waits=len(waits),
                ended_by_image=sum(o=='IMAGE' for _,o in waits),timed_out=sum(o=='TIMEOUT' for _,o in waits),
                median_s=spent[len(spent)//2] if spent else None,max_s=spent[-1] if spent else None)
        if cfg.get('webcam'):
            # Display only: a failure here is recorded, it does not change the session status.
            try:
                record=webcam.receipt(root,cfg)
                with (root/'WEBCAM.json').open('x') as f:f.write(json.dumps(record,indent=1,allow_nan=False))
                result['webcam']=dict(camera_source=cfg['camera_source'],device=cfg['webcam']['device'],
                    receipt=descriptor(root/'WEBCAM.json'),accepted=record['accepted'],disconnects=record['disconnects'],
                    capture_to_display_s=record['capture_to_display_s'],
                    capture_to_publication_s=record['capture_to_publication_s'])
            except Exception as exc:
                result['webcam']=dict(camera_source=cfg['camera_source'],receipt_error=f'{type(exc).__name__}: {exc}')
        result.update(terminal_ns=now(),elapsed_s=(now()-began)/NS,storage_peak_observed=store.high_water,
                      retired_payloads=store.retired,session_bytes_before_terminal=store.size(),disk_limit_bytes=store.cap)
        try:store.external_usage()
        except OSError as exc:result['external_final_observation_error']=str(exc)
        result['external_logs']={str(p):row for p,row in store.logs.items()}
        atomic_json(root/'TDM_RECEIPT.json',result)
        if (root/'HOST_TIMES.jsonl').is_file():
            from audit_v3 import report
            report(root)
    return result


def parser():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path);p.add_argument('--boot-dir',type=Path)
    p.add_argument('--seconds',type=int,default=300);p.add_argument('--extend',type=int,default=300)
    p.add_argument('--windows',type=int,choices=(16,64),default=16)
    p.add_argument('--ota',action='store_true',help='two VERT2450 antennas after the same conducted gate; without --boot-dir, rehearse with the shim')
    p.add_argument('--day-recorders',type=Path,help=argparse.SUPPRESS)
    p.add_argument('--sense-every',type=int,default=1)
    p.add_argument('--image',choices=('P3PDUA','P3PDUA_A2'),default='P3PDUA',help='P3PDUA_A2 selects the A2 TDM native (with --ota: the A2 OTA native)')
    p.add_argument('--ota-geometry',help='with --ota: actual geometry for the wiring question, recorded in RF_AUTH.json '
                   '(default question text: 雙 VERT2450 約 13 cm)')
    p.add_argument('--jpeg-tbs',type=int,choices=(1,2),default=1,
                   help='maximum QPSK transport blocks per JPEG; use actual JPEG length for admission')
    p.add_argument('--upload-period',type=float,default=1.0,help='phone capture period in seconds')
    p.add_argument('--polarity-correct',action='store_true',help='also publish the signed-window SENSE RD map')
    p.add_argument('--keep',type=int,default=8);p.add_argument('--disk-mib',type=int,default=2048)
    p.add_argument('--evidence-log',type=Path,action='append',default=[],
                   help='also charge growth of this operator-owned capture log to the session disk limit')
    p.add_argument('--port',type=int,default=8765)
    p.add_argument('--phone-origin',help='public HTTPS origin for the optional camera-only Serve proxy')
    p.add_argument('--phone-port',type=int,default=18765,help='loopback camera backend for --phone-origin')
    p.add_argument('--fixture',type=Path,action='append')
    p.add_argument('--producer-jpeg',type=Path,action='append',help='cycle a JPEG through the existing /api/camera file producer')
    p.add_argument('--webcam',help="USB webcam V4L2 device on this Host (e.g. /dev/video0) instead of the phone page; "
                   "'test-pattern' runs the same program on GStreamer videotestsrc (webcam.py)")
    p.add_argument('--joint-image-wait',type=float,
                   help='with --webcam and --schedule joint: with no new JPEG, wait up to this many seconds for one before '
                   'the frame101 fallback SENSE (default 1.5; 0 = the original immediate fallback; at most 5)')
    p.add_argument('--webcam-test-presence',type=Path,help='shim only, with --webcam test-pattern: this path stands in '
                   'for the device node (remove it to unplug, create it to plug in again)')
    p.add_argument('--drop-seq',type=int,action='append',default=[])
    p.add_argument('--ota-demo',action='store_true',help='with --ota and --ota-geometry: live demo; an empty burst '
                   '(no RX window, no IQ) is DEGRADED and the session continues, N consecutive ones stop it; '
                   f'a COMM CRC failure likewise, {CRC_FAILURE_LIMIT} consecutive ones stop it')
    p.add_argument('--empty-burst-limit',type=int,default=10,help='with --ota-demo: consecutive empty bursts that stop the session')
    p.add_argument('--empty-burst',type=int,action='append',default=[],help='shim only: no RX window at this burst ordinal')
    p.add_argument('--extra-burst',type=int);p.add_argument('--fault-burst',type=int)
    p.add_argument('--schedule',choices=('tdm','joint'),required=True,
                   help='tdm: SENSE then COMM (003); joint: one camera TB replayed over the burst for image and RD')
    p.add_argument('--corrupt-w1',type=int,action='append',default=[],
                   help='shim only: noise in receive ordinal 1 of this burst ordinal (CRC failure, RD windows kept)')
    p.add_argument('--corrupt-all',type=int,action='append',default=[],
                   help='shim only (demo_prep_007): noise in every window of this burst ordinal (w1 and re-decode fail)')
    pair=lambda text:tuple(int(x) for x in text.split(':',1))
    p.add_argument('--drop-window',type=pair,action='append',default=[],help='shim only, B:K: no IQ for window K of burst B (stamp kept)')
    p.add_argument('--drop-from',type=pair,action='append',default=[],help='shim only, B:K: no IQ for windows >= K of burst B')
    p.add_argument('--shim-authorization',type=Path,help='loopback test only: pin this authorization record in '
                   'the OFFLINE_SHIM native config; native_joint2 checks its joint record (JOINT_AUTH_MISMATCH)')
    p.add_argument('--serial-products',action='store_true',
                   help='JOINT: RD, then decode, on one thread (the 005 order); default: RD and decode concurrently')
    p.add_argument('--native-durability',choices=('SESSION_END','STRICT'),default='SESSION_END',
                   help='tuned native: SESSION_END defers the fsync of iq.bin/WINDOWS.json/Grid.index.json to the '
                        'session-end syncfs (default); STRICT keeps every native fsync as native_joint2')
    p.add_argument('--producer-period',type=float,default=.06,
                   help='loopback file producer: seconds after the encoder takes a JPEG before the next (003: 0.06)')
    return p

def _deferred():
    """demo_prep_006/demo.py loaded by file (its pins of 004/005 are checked on load): SessionEndSync and syncfs."""
    import importlib.util
    spec=importlib.util.spec_from_file_location('demo_prep_006_demo',R/'demo_prep_006/demo.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def finish(root,result,sync,d6,schedule,sync_call=None):
    """One syncfs after run(), then DURABILITY.json (real fsync); demo_prep_006.finish with this entry named."""
    result=d6.finish(root,result,sync,sync_call=sync_call or d6.syncfs,schedule=schedule)
    record=load(root/'DURABILITY.json')
    record.update(entry=descriptor(Path(__file__)),base=descriptor(R/'demo_prep_005/demo.py'),
                  entry_006=descriptor(R/'demo_prep_006/demo.py'),variant='JOINT_V1_TUNED')
    record['native']=native_durability(root)
    record['rules']['native']=('native_tuned durability.mode '+record['native']['mode']+
                               ': iq.bin, WINDOWS.json, Grid.index.json of SENSE/JOINT bursts deferred; others immediate')
    result.setdefault('durability',{})['native_mode']=record['native']['mode']
    atomic_json(root/'DURABILITY.json',record)
    return result


def main(argv=None,sync_call=None):
    a=parser().parse_args(argv)
    d6=_deferred()
    sync=d6.SessionEndSync()
    sync.install()
    try:
        result=run(a)
    finally:
        sync.restore()
    root=a.output.resolve()
    if root.is_dir():
        result=finish(root,result,sync,d6,a.schedule,sync_call)
    return result


if __name__=='__main__':
    result=main()
    print(result['status'],result['end_reason'],flush=True)
    sys.exit(int(result['status']=='FAULT'))
