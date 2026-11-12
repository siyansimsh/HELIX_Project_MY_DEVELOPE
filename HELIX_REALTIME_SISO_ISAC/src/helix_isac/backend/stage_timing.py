"""Bounded controller timing, using one Host thread's clocks only."""
from collections import deque
import time
from ..storage import observe_atomic_writes


class StageTiming:
    def __init__(self,capacity=512):
        if type(capacity) is not int or not 1<=capacity<=2048:raise ValueError('timing capacity must be 1..2048')
        self.spans=deque(maxlen=capacity);self.totals={};self.sequence=0;self.selected=0;self.atomic_totals={};self.batch_totals={}

    def atomic(self,stage,event):
        if event.get('kind')=='PAYLOAD_BATCH_V1':
            row=self.batch_totals.setdefault(stage+':'+event['operation'],dict(calls=0,failed=0,files=0,bytes=0,wall_ns=0,
                staging_wall_ns=0,file_fsync_sum_ns=0,directory_fsync_ns=0,max_workers=0))
            row['calls']+=1;row['failed']+=int(event['status']!='PASS');row['max_workers']=max(row['max_workers'],event['workers'])
            for key in ['files','bytes','wall_ns','staging_wall_ns','file_fsync_sum_ns','directory_fsync_ns']:row[key]+=event[key]
            return
        row=self.atomic_totals.setdefault(stage,dict(calls=0,failed=0,bytes=0,wall_ns=0,file_fsync_ns=0,directory_fsync_ns=0,replace_ns=0))
        row['calls']+=1;row['failed']+=int(event['status']!='PASS')
        for key in ['bytes','wall_ns','file_fsync_ns','directory_fsync_ns','replace_ns']:row[key]+=event.get(key,0)

    def call(self,stage,action,*,ordinal=None):
        start=time.monotonic_ns();cpu=time.thread_time_ns();status='PASS';error=None;result=None
        try:
            with observe_atomic_writes(lambda event:self.atomic(stage,event)):
                result=action();return result
        except BaseException as problem:
            status='FAILED';error=type(problem).__name__;raise
        finally:
            end=time.monotonic_ns();elapsed=end-start;used=time.thread_time_ns()-cpu
            row=self.totals.setdefault(stage,dict(calls=0,failed=0,wall_ns=0,thread_cpu_ns=0,max_wall_ns=0))
            row['calls']+=1;row['failed']+=int(status!='PASS');row['wall_ns']+=elapsed;row['thread_cpu_ns']+=used
            row['max_wall_ns']=max(row['max_wall_ns'],elapsed)
            if stage not in ('encoder.collect','decoder.collect','encoder.collect_finish') or result is not None or elapsed>=1_000_000 or error:
                self.spans.append(dict(sequence=self.sequence,stage=stage,ordinal=ordinal,start_ns=start,end_ns=end,
                    wall_ns=elapsed,thread_cpu_ns=used,status=status,error_type=error));self.selected+=1
            self.sequence+=1

    def snapshot(self):
        return dict(schema='HELIX_HOST_STAGE_TIMING_V1',clock='Python time.monotonic_ns / time.thread_time_ns; same coordinator thread',
            scope='inclusive stage durations; nested stages overlap; no RF or cross-clock subtraction',
            capacity=self.spans.maxlen,call_count=self.sequence,span_count=self.selected,retained_spans=list(self.spans),
            omitted_fast_poll_spans=self.sequence-self.selected,evicted_spans=max(0,self.selected-len(self.spans)),
            totals={k:dict(v) for k,v in self.totals.items()},atomic_write_totals={k:dict(v) for k,v in self.atomic_totals.items()},
            payload_batch_totals={k:dict(v) for k,v in self.batch_totals.items()},
            payload_batch_scope='bounded parallel file fsync; file_fsync_sum_ns can exceed staging wall time; not additive to inclusive stages',
            atomic_write_scope='same-thread atomic_bytes only; excludes MATLAB/native/HTTP worker writes; nested stages charged to innermost stage')
