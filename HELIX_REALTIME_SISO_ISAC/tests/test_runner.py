"""Admission and terminal semantics of the actual managed Host runner."""
import tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
from helix_isac import runner,processes
from helix_isac.storage import atomic_json,atomic_bytes,load,descriptor


class RunnerGateTests(unittest.TestCase):
    def test_stop_epoch_is_not_reset_by_a_later_preflight_step(self):
        with tempfile.TemporaryDirectory() as d,patch.object(runner,'PROJECT',Path(d)):
            base=Path(d);root=base/'results/job';marker=base/'state/runtime/STOP_ALL.json'
            atomic_json(marker,dict(requested_host_monotonic_ns=100))
            self.assertTrue(runner.requested_stop(root,99));self.assertTrue(runner.requested_stop(root,100))
            self.assertFalse(runner.requested_stop(root,101))
            atomic_json(root/'runner/STOP_REQUEST.json',dict(reason='local'))
            self.assertTrue(runner.requested_stop(root,101))

    def test_stop_while_waiting_for_admission_never_calls_popen(self):
        with tempfile.TemporaryDirectory() as d,patch.object(runner,'PROJECT',Path(d)), \
             patch.object(runner,'tracked_processes',return_value=[]),patch.object(runner.subprocess,'Popen') as popen:
            base=Path(d);entry=base/'scripts/test-full-rx-path';entry.parent.mkdir();entry.write_text('fixture')
            started=time.monotonic_ns();atomic_json(base/'state/runtime/STOP_ALL.json',dict(requested_host_monotonic_ns=started))
            root=base/'results/rejected'
            with self.assertRaises(SystemExit) as end:runner.admit(root,entry,started_ns=started)
            self.assertEqual(end.exception.code,0);popen.assert_not_called()
            self.assertEqual(load(root/'RUNNER_RECEIPT.json')['status'],'STOPPED_BEFORE_ADMISSION')

    def test_local_view_excludes_only_own_identity_and_never_hides_another_actor(self):
        own=dict(process_identity={'pid':1,'start_ticks':2});other=dict(process_identity={'pid':1,'start_ticks':3})
        w=runner.Worker(Path('/tmp'),dict(operation_started_ns=1),own)
        with patch.object(runner,'tracked_processes',return_value=[own,other]):self.assertEqual(w.others(),[other])

    def test_missing_origin_pid_is_not_a_runner_completion_witness(self):
        record=dict(pid=123,root='/tmp/missing',kind='HOST_RTL_RUNNER',process_identity=dict(pid=123,start_ticks=2,pid_namespace='A'))
        with patch.object(processes,'namespace_id',return_value='A'),patch.object(processes,'process_identity',return_value=None):
            self.assertEqual(processes.observed_state(record),'UNKNOWN_RUNNER_WAIT_WITNESS')

    def test_persistent_pause_and_stop_finalization_gate_do_not_resume_old_work(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);marker=base/'state/runtime/STOP_ALL.json'
            atomic_json(marker,dict(requested_host_monotonic_ns=100,requested_action='pause',finalized=False))
            self.assertEqual(processes.host_admission_error(base,101),'HOST_PAUSED_REQUIRES_EXPLICIT_RESUME')
            atomic_json(marker,dict(load(marker),finalized=True))
            self.assertEqual(processes.host_admission_error(base,101),'HOST_PAUSED_REQUIRES_EXPLICIT_RESUME')
            atomic_json(marker,dict(load(marker),resumed_host_monotonic_ns=102))
            self.assertIsNone(processes.host_admission_error(base,103))
            self.assertEqual(processes.host_admission_error(base,99),'STOP_DURING_PREFLIGHT')
            atomic_json(marker,dict(requested_host_monotonic_ns=100,requested_action='stop',finalized=False))
            self.assertEqual(processes.host_admission_error(base,103),'HOST_STOP_FINALIZING')
            atomic_json(marker,dict(load(marker),finalized=True));self.assertIsNone(processes.host_admission_error(base,103))

    def test_explicit_resume_requires_no_owned_actor_and_never_starts_a_process(self):
        from helix_isac import cli
        with tempfile.TemporaryDirectory() as d,patch.object(cli,'PROJECT',Path(d)),patch.object(cli,'CURRENT',Path(d)/'state/runtime/CURRENT.json'), \
             patch.object(cli.checkpoint,'resume_check',return_value=dict(status='CONSISTENT',checkpoint_status='PAUSED')), \
             patch.object(cli,'save_current',return_value=dict(generation='test')) as saved,patch.object(cli.subprocess,'Popen') as popen, \
             patch.object(cli,'tracked_processes',return_value=[{'unknown':'actor'}]) as actors:
            marker=Path(d)/'state/runtime/STOP_ALL.json';atomic_json(marker,dict(requested_host_monotonic_ns=1,requested_action='pause',finalized=True))
            with self.assertRaisesRegex(RuntimeError,'owned'):cli.resume_host()
            self.assertNotIn('resumed_host_monotonic_ns',load(marker));saved.assert_not_called();popen.assert_not_called()
            actors.return_value=[];result=cli.resume_host();self.assertEqual(result['status'],'HOST_RESUMED_NO_RF')
            self.assertEqual(result['rf_operations'],0);popen.assert_not_called();saved.assert_called_once_with('ACTIVE')
            self.assertGreater(load(marker)['resumed_host_monotonic_ns'],1)

    def test_stop_mid_archive_preserves_exact_partial_prefix_without_complete_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            repo=Path(d);project=repo/'HELIX_REALTIME_SISO_ISAC';root=project/'results/job'
            for name in ['a.py','b.py']:
                path=project/'src'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(name)
            sources={str(p.relative_to(repo)):descriptor(p)['sha256'] for p in sorted((project/'src').glob('*'))}
            owner=runner.Worker(root,dict(operation_started_ns=1,nonce='test'),dict(process_identity={'pid':1}))
            def copy_then_stop(path,data):
                atomic_bytes(path,data);atomic_json(root/'STOP_REQUEST.json',dict(reason='constructed mid-archive stop'))
            with patch.object(runner,'PROJECT',project),patch.object(runner,'REPO',repo),patch.object(runner,'atomic_bytes',side_effect=copy_then_stop):
                with self.assertRaises(SystemExit):owner.archive(sources)
            partial=load(root/'runner/PARTIAL_ARCHIVE.json');self.assertEqual(partial['archived_files'],1);self.assertFalse(partial['complete'])
            self.assertEqual(Path(partial['files'][0]['archive']['path']).read_text(),'a.py')
            self.assertFalse((root/'SOURCE_ARCHIVE.json').exists());self.assertFalse((root/'source_archive/src/b.py').exists())
            self.assertEqual(load(root/'runner/OUTCOME.json')['status'],'STOPPED_BY_REQUEST')

    def test_wait_witness_still_needs_matching_durable_completion_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);stage=root/'runner';stage.mkdir()
            record=dict(pid=123,root=str(stage),kind='HOST_RTL_RUNNER',process_identity=dict(pid=123,start_ticks=2,pid_namespace='A'))
            atomic_json(stage/'PROCESS.json',record);registry=stage/'registry.json'
            updated=processes.publish_terminal(record,registry,returncode=0)
            self.assertEqual(processes.observed_state(updated),'FINALIZING_RUNNER_RECEIPT')
            receipt=dict(schema='HELIX_RTL_RUNNER_RECEIPT_V1',terminal=updated['terminal'],process=descriptor(stage/'PROCESS.json'),owned_processes_after=[])
            atomic_json(root/'RUNNER_RECEIPT.json',receipt)
            with patch.object(processes,'namespace_id',return_value='FOREIGN'):
                self.assertEqual(processes.observed_state(updated),'STOPPED_WITNESSED')
            receipt['owned_processes_after']=[{'unresolved':True}];atomic_json(root/'RUNNER_RECEIPT.json',receipt)
            self.assertEqual(processes.observed_state(updated),'UNKNOWN_RUNNER_CLEANUP')


class RunnerArtifactTests(unittest.TestCase):
    def test_saved_sigterm_forwarding_keeps_its_executed_manager_identity(self):
        from helix_isac.storage import PROJECT,checked
        q=load(PROJECT/'results/runner_lifecycle_validation_001/TOOL_SIGNAL_QA_002.json')
        self.assertEqual(q['status'],'PASS');self.assertEqual(q['owned_processes_after'],[])
        self.assertEqual(load(checked(q['tool_terminal']))['returncode'],0)
        command=load(checked(q['source_command']))
        archived=PROJECT/'results/runner_tool_signal_002/source_archive/src/helix_isac/runner.py'
        self.assertEqual(descriptor(archived)['sha256'],command['manager']['sha256'])
        self.assertEqual(load(checked(q['runner']))['status'],'STOPPED_BY_REQUEST')

    def test_saved_foreign_observer_remains_unknown_until_origin_wait_witness(self):
        from helix_isac.storage import PROJECT,checked
        q=load(PROJECT/'results/runner_lifecycle_validation_001/FOREIGN_PAUSE_QA_003.json')
        self.assertEqual(q['status'],'PASS');self.assertNotEqual(q['worker_namespace'],q['observer_namespace'])
        before=load(checked(q['before']));self.assertEqual(before['worker']['process_observation'],'UNKNOWN_FOREIGN_PID_NAMESPACE')
        checked(before['cli'])
        # The new parent-wait audit changes processes.py. Preserve the exact
        # historical observer implementation; current namespace behavior and
        # audit rejection are independently covered by ProcessTests.
        seal=load(PROJECT/'results/configured_rx_synth_validation_001/CURRENT_SOURCE_ARCHIVE.json')
        archived=next(row['archive'] for row in seal['files'] if row['original']['path']==before['processes']['path'])
        checked(archived);self.assertEqual(archived['sha256'],before['processes']['sha256'])
        self.assertEqual(q['resume_check']['checkpoint_status'],'PAUSED');self.assertEqual(q['owned_processes_after'],[])
        self.assertEqual(load(PROJECT/'results/runner_lifecycle_validation_001/FOREIGN_HOST_RESUME_003.stdout')['status'],'HOST_RESUMED_NO_RF')

    def test_saved_persistent_pause_gate_keeps_eight_cases_and_scoped_dependencies(self):
        from helix_isac.storage import PROJECT,checked
        root=PROJECT/'results/runner_lifecycle_004';r=load(root/'RUNNER_LIFECYCLE_QA.json')
        self.assertEqual(r['status'],'PASS');self.assertEqual(len(r['cases']),8);self.assertEqual(r['owned_processes_after'],[])
        pins=load(checked(r['sources']))['source_sha256']
        # The manager entry allowlist now also admits synthesis. Preserve the
        # exact old manager archive; new Vivado evidence covers that new entry.
        manager=root/'fresh_normal/source_archive/src/helix_isac/runner.py'
        self.assertEqual(descriptor(manager)['sha256'],pins['HELIX_REALTIME_SISO_ISAC/src/helix_isac/runner.py'])
        # Preserve the exact checkpoint version used by the historical cases.
        # CURRENT_STATUS adds document generation/recovery to the current
        # save/resume functions, covered by CheckpointTests; it does not upgrade
        # these eight archived cases to an execution of the new checkpoint.
        # The lifecycle fixture retained only its manager there. A later full
        # source seal retains the exact checkpoint bytes matching its SHA pin.
        seal=load(PROJECT/'results/configured_rx_synth_validation_001/CURRENT_SOURCE_ARCHIVE.json')
        archived=next(row['archive'] for row in seal['files'] if row['original']['path']==str(PROJECT/'src/helix_isac/checkpoint.py'))
        checked(archived)
        self.assertEqual(archived['sha256'],pins['HELIX_REALTIME_SISO_ISAC/src/helix_isac/checkpoint.py'])
        process_archive=next(row['archive'] for row in seal['files'] if row['original']['path']==str(PROJECT/'src/helix_isac/processes.py'))
        checked(process_archive)
        self.assertEqual(process_archive['sha256'],pins['HELIX_REALTIME_SISO_ISAC/src/helix_isac/processes.py'])
        for name in ['src/helix_isac/cli.py','scripts/test-rtl-runner-lifecycle','scripts/test-full-rx-path','scripts/test-full-rx-faults','scripts/test-rxr1-control','tests/runner_fixture.py','tests/runner_tool_fixture.py']:
            self.assertEqual(descriptor(PROJECT/name)['sha256'],pins['HELIX_REALTIME_SISO_ISAC/'+name])
        self.assertEqual(load(root/'invocations/explicit-host-resume/stdout')['rf_operations'],0)
        self.assertFalse((root/'paused_rejected').exists())

    def test_actual_entrypoints_preflight_and_host_cli_have_seven_complete_lifecycle_cases(self):
        from helix_isac.storage import PROJECT,checked
        r=load(PROJECT/'results/runner_lifecycle_002/RUNNER_LIFECYCLE_QA.json')
        self.assertEqual(r['status'],'PASS');self.assertEqual(len(r['cases']),7);self.assertEqual(r['owned_processes_after'],[])
        self.assertFalse(r['compiler_or_dut_executed']);self.assertEqual(r['rf_operations'],0)
        for row in r['invocations']:
            process=load(checked(row['process']));terminal=load(checked(row['terminal']))
            self.assertEqual(process['process_identity'],terminal['process_identity']);self.assertEqual(row['returncode'],terminal['returncode'])

    def test_paused_preflight_has_no_archive_and_fresh_resume_changes_identity(self):
        from helix_isac.storage import PROJECT
        root=PROJECT/'results/runner_lifecycle_002'
        first=load(root/'full_preflight/runner/CONFIG.json');fresh=load(root/'fresh_normal/runner/CONFIG.json')
        self.assertNotEqual(first['nonce'],fresh['nonce']);self.assertGreater(fresh['operation_started_ns'],first['operation_started_ns'])
        self.assertFalse((root/'full_preflight/SOURCE_ARCHIVE.json').exists())
        self.assertEqual(load(root/'full_preflight/RUNNER_RECEIPT.json')['status'],'STOPPED_BY_REQUEST')
        check=load(root/'invocations/resume-check-paused/stdout');self.assertEqual(check['checkpoint_status'],'PAUSED');self.assertEqual(check['currently_owned_processes'],[])

    def test_failed_ready_race_keeps_original_pending_snapshot_and_later_terminal_distinct(self):
        from helix_isac.storage import PROJECT
        root=PROJECT/'results/runner_lifecycle_001';r=load(root/'RUNNER_LIFECYCLE_QA.json')
        self.assertEqual(r['status'],'FAILED');self.assertEqual(len(r['cases']),4);self.assertTrue(r['owned_processes_after'])
        closure=load(PROJECT/'results/runner_lifecycle_validation_001/FIRST_QA_CLEANUP.json')
        self.assertEqual(closure['owned_processes_after'],[]);self.assertEqual(closure['tool_exit_code'],2);self.assertTrue(closure['no_forced_kill'])

    def test_actual_current_worker_failure_and_missing_outcome_never_become_pass(self):
        from helix_isac.storage import PROJECT,checked
        root=PROJECT/'results/runner_lifecycle_002'
        failed=load(root/'failure/RUNNER_RECEIPT.json');abrupt=load(root/'abrupt/RUNNER_RECEIPT.json')
        self.assertEqual((failed['status'],abrupt['status']),('FAILED','FAILED'))
        self.assertEqual((failed['worker_returncode'],abrupt['worker_returncode']),(1,7))
        self.assertIn('constructed Host fixture failure',load(checked(failed['outcome']))['failure']);self.assertIsNone(abrupt['outcome'])
