"""File/dir barriers, bounded parallelism and admission/ACK failure boundaries."""
import os
from pathlib import Path
import stat
import tempfile
import threading
import unittest
from unittest.mock import Mock,patch
from helix_isac.durable_payloads import PayloadWriter
from helix_isac.backend.stage_timing import StageTiming
from helix_isac.communication import encoder_session as encoder
from helix_isac.storage import PROJECT,atomic_bytes,atomic_json,checked,descriptor,load
from helix_isac.communication.trace import verify_runtime_display


class PayloadBarrierTests(unittest.TestCase):
    def test_all_file_fsyncs_finish_before_any_publish_and_one_directory_fsync(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);writer=PayloadWriter(root,anchor=root);barrier=threading.Barrier(4);lock=threading.Lock()
            real_sync,real_link=os.fsync,os.link;files=[];directories=[];links=[]
            def sync(fd):
                if stat.S_ISREG(os.fstat(fd).st_mode):
                    barrier.wait(timeout=5);real_sync(fd)
                    with lock:files.append(fd)
                else:directories.append(fd);real_sync(fd)
            def link(a,b):
                self.assertEqual(len(files),4);links.append(b);real_link(a,b)
            timer=StageTiming()
            with patch.object(os,'fsync',sync),patch.object(os,'link',link):
                timer.call('payload',lambda:writer.write([(root/f'{i}.tb',bytes([i])*2688) for i in range(4)]))
            self.assertEqual((len(links),len(directories)),(4,1))
            self.assertEqual(len(list(root.iterdir())),4)
            metrics=timer.snapshot()['payload_batch_totals']['payload:create']
            self.assertEqual((metrics['calls'],metrics['files'],metrics['max_workers'],metrics['failed']),(1,4,4,0))

    def test_new_directory_entries_sync_from_leaf_through_existing_root(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);writer=PayloadWriter(root,anchor=root);real=os.fsync;dirs=[]
            def sync(fd):
                if stat.S_ISDIR(os.fstat(fd).st_mode):dirs.append(Path(os.readlink(f'/proc/self/fd/{fd}')))
                real(fd)
            with patch.object(os,'fsync',sync):writer.write([(root/'one/two/item',b'payload')])
            self.assertEqual(dirs,[root/'one/two',root/'one',root])

    def test_file_fsync_failure_publishes_nothing_and_poisoned_writer_cannot_continue(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);writer=PayloadWriter(root,anchor=root);problem=OSError('expected file fsync EIO')
            with patch.object(os,'fsync',side_effect=problem):
                with self.assertRaises(OSError) as caught:writer.write([(root/'a',b'payload'),(root/'b',b'payload')])
            self.assertIs(caught.exception,problem);self.assertEqual(list(root.iterdir()),[])
            with self.assertRaisesRegex(RuntimeError,'fresh session'):writer.write([(root/'later',b'payload')])

    def test_directory_fsync_failure_preserves_unadmitted_payload_without_success(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);writer=PayloadWriter(root,anchor=root);real=os.fsync
            def sync(fd):
                if stat.S_ISDIR(os.fstat(fd).st_mode):raise OSError('expected directory fsync EIO')
                real(fd)
            with patch.object(os,'fsync',sync):
                with self.assertRaisesRegex(OSError,'directory fsync'):writer.write([(root/'a',b'payload')])
            self.assertEqual((root/'a').read_bytes(),b'payload');self.assertTrue(writer.failed)

    def test_no_reuse_escape_symlink_duplicate_or_unbounded_input(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);writer=PayloadWriter(root,anchor=root)
            atomic_bytes(root/'existing',b'old');(root/'alias').symlink_to(root/'new')
            for items in [[(root.parent/'escape',b'x')],[(root/'alias',b'x')],[(root/'x',b'a'),(root/'x',b'b')],
                [(root/'large',b'x'*(writer.max_bytes+1))],[(root/f'p{i}',b'x') for i in range(writer.max_files+1)]]:
                with self.assertRaises(ValueError):writer.write(items)
            with self.assertRaises(FileExistsError):writer.write([(root/'existing',b'new')])
            self.assertEqual((root/'existing').read_bytes(),b'old');self.assertFalse((root/'new').exists())

    def test_sync_existing_rejects_changed_worker_product(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);writer=PayloadWriter(root,anchor=root);atomic_bytes(root/'product',b'old');pin=descriptor(root/'product')
            atomic_bytes(root/'product',b'bad')
            with self.assertRaisesRegex(ValueError,'identity mismatch'):writer.sync_existing([pin])
            self.assertTrue(writer.failed)

    def test_payload_published_by_another_writer_is_never_replaced(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);writer=PayloadWriter(root,anchor=root);real=writer._publish
            def concurrent(items,slots,check):
                atomic_bytes(root/'a',b'other owner');real(items,slots,check)
            with patch.object(writer,'_publish',concurrent):
                with self.assertRaises(FileExistsError):writer.write([(root/'a',b'new')])
            self.assertEqual((root/'a').read_bytes(),b'other owner')

    def test_unbounded_generator_and_directory_budget_stop_before_file_creation(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);writer=PayloadWriter(root,anchor=root);count=[]
            def forever():
                i=0
                while True:
                    count.append(i);yield root/f'file_{i}',b'x';i+=1
            with self.assertRaisesRegex(ValueError,'file budget'):writer.write(forever())
            self.assertEqual(len(count),writer.max_files+1);self.assertEqual(list(root.iterdir()),[])
            writer.max_directories=2
            with self.assertRaisesRegex(ValueError,'directory budget'):writer.write([(root/'a/b/c/item',b'x')])
            self.assertEqual(list(root.iterdir()),[])


class AdmissionBarrierTests(unittest.TestCase):
    frame=PROJECT/'results/multitb_camera_001/camera/HOST_SYNTH_MULTI_TB/0000000000000001/FRAME.json'
    profile=PROJECT/'results/camera_encode_001/plan/plan.json'

    def test_stop_after_payload_barrier_never_publishes_encoder_admission(self):
        with tempfile.TemporaryDirectory() as d,patch.object(encoder,'PROJECT',Path(d)):
            session=encoder.RuntimeEncoderSession(self.profile,Path(d)/'results/encoder');session.ready=True
            stopped=threading.Event();real=session.writer._sync_directories
            def sync(paths):
                value=real(paths);stopped.set();return value
            def stop():
                if stopped.is_set():raise encoder.EncoderStopped('stop at payload barrier')
            try:
                with patch.object(session.writer,'_sync_directories',sync),patch.object(session,'check_stop',stop):
                    with self.assertRaises(encoder.EncoderStopped):session.publish(self.frame)
                self.assertFalse((session.root/'ipc/ADMIT_000.json').exists());self.assertEqual(session.submitted,0)
                self.assertTrue((session.root/'ipc/JOB_000.json').exists())  # Unadmitted; not rolled back or replayed.
            finally:session.close()

    def test_worker_product_persistence_failure_prevents_ack_and_verified_row(self):
        reference=load(PROJECT/'results/multitb_encode_001/ENCODE_RECEIPT.json')['jobs'][0]
        with tempfile.TemporaryDirectory() as d,patch.object(encoder,'PROJECT',Path(d)):
            session=encoder.RuntimeEncoderSession(self.profile,Path(d)/'results/encoder');session.ready=True
            process=Mock();process.poll.return_value=None;session.process=process
            try:
                session.publish(self.frame);output=Path(session.pending['spec']['output']);waves=[]
                for i,pin in enumerate(reference['waveforms']):
                    path=output/f'Waveform_{i}.bin';atomic_bytes(path,Path(pin['path']).read_bytes());waves.append(descriptor(path))
                product=output/'waveforms.json';atomic_json(product,dict(items=waves))
                atomic_json(session.root/'ipc/DONE_000.json',dict(status='ENCODE_PASS',ordinal=0,product=str(product),
                    product_sha256=descriptor(product)['sha256'],canonical_encode_ms=0))
                with patch.object(session.writer,'sync_existing',side_effect=OSError('expected worker fsync EIO')):
                    with self.assertRaisesRegex(OSError,'worker fsync'):session.collect()
                self.assertFalse((session.root/'ipc/ACK_000.json').exists());self.assertEqual(session.rows,[])
                self.assertIsNotNone(session.pending)
            finally:process.poll.return_value=0;session.close()


class PayloadCrashEvidenceTests(unittest.TestCase):
    def test_actual_child_crashes_do_not_admit_partial_payloads(self):
        receipt=load(PROJECT/'results/durable_payload_tests_001/PAYLOAD_TEST_RECEIPT.json')
        self.assertEqual((receipt['status'],len(receipt['scenarios'])),('PASS',4))
        for row in receipt['scenarios']:
            terminal=load(checked(row['terminal']));self.assertTrue(terminal['observed_terminal'])
            self.assertEqual(terminal['returncode'],row['expected_exit'])
            self.assertEqual(row['state'],'COMMITTED_TEST_PAYLOADS' if row['scenario']=='marker' else 'STAGED_UNADMITTED_NO_REPLAY')

    def test_actual_https_pipeline_preserves_all_payloads_with_product_barriers(self):
        root=PROJECT/'results/durable_https_001'
        result=verify_runtime_display(root/'RUNTIME_RECEIPT.json',root/'chrome/BROWSER_RECEIPT.json')
        self.assertEqual((result['jobs'],result['crc_pass'],result['decoded_frames'],result['displayed_frame_count']),(6,6,6,6))
        timing=load(root/'HOST_STAGE_TIMING.json')['payload_batch_totals']
        self.assertEqual((timing['encoder.collect:sync_existing']['calls'],timing['encoder.collect:sync_existing']['files']),(6,18))
        self.assertEqual((timing['decoder.collect:sync_existing']['calls'],timing['decoder.collect:sync_existing']['files']),(6,42))
        self.assertTrue(all(v['failed']==0 and v['max_workers']<=4 for v in timing.values()))

    def test_actual_multitb_pipeline_keeps_all_fragments_and_three_onloads(self):
        root=PROJECT/'results/durable_multitb_001'
        result=verify_runtime_display(root/'RUNTIME_RECEIPT.json',root/'chrome/BROWSER_RECEIPT.json')
        self.assertEqual((result['jobs'],result['crc_pass'],result['decoded_frames'],result['displayed_frame_count']),(9,9,3,3))
        self.assertTrue(all(len(row['frame_sources'])==3 for row in result['displayed_frames']))
