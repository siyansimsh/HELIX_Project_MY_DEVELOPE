"""Host-only regression for the single-JPEG P3 board-lease entry.

All parent executions are mocks.  LOCK paths live in TemporaryDirectory;
this module never opens a UART, packet socket, or RFSoC control interface.
"""
from __future__ import annotations

from contextlib import nullcontext
import fcntl
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch


REPO = Path(__file__).resolve().parents[3]
SOURCE = REPO / "tools/helix_isac_demo"
MP4 = REPO / "tools/helix_mp4_file_demo"


def load_module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def coordinator_at(path: Path, name: str) -> ModuleType:
    # The generated operator imports its own copy of the unchanged P3 lease.
    lease_path = path.parent / "resource_lease.py"
    if not lease_path.is_file():
        lease_path = MP4 / "resource_lease.py"  # source template uses the canonical P3 module
    lease = load_module(name + "_lease", lease_path)
    with patch.dict(sys.modules, {"resource_lease": lease}):
        module = load_module(name, path)
    # board_lease resolves its own module through sys.modules at call time.
    sys.modules[name] = module
    return module


def fake_parent(lock_path: Path) -> ModuleType:
    parent = ModuleType("fake_p3_parent")
    parent.LOCK = lock_path
    parent._capture_owner_lock = None
    parent.pd = SimpleNamespace(subprocess=subprocess)
    parent.execute = Mock()
    return parent


class SingleBoardLeaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="isac_lease_host_only_")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.lock = self.root / "BOARD_EXCLUSIVE.lock"
        self.coordinator = coordinator_at(
            SOURCE / "p3_single_capture_coordinator.py", "isac_source_coordinator_test"
        )

    def assert_released(self, parent: ModuleType) -> None:
        self.assertIsNone(parent._capture_owner_lock)
        with self.lock.open("a+") as separate:
            fcntl.flock(separate.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

    def test_lawful_lease_enters_mocked_parent(self) -> None:
        parent = fake_parent(self.lock)
        original_pd = parent.pd.subprocess
        original_manager = self.coordinator.subprocess
        borrowed = []

        def execute(proposal, authority):
            with self.coordinator.parent_lock(parent.LOCK, parent._capture_owner_lock) as held:
                borrowed.append(held.fileno())
            return (proposal, authority)

        parent.execute.side_effect = execute
        with self.coordinator.board_lease(parent) as held:
            self.assertEqual(
                self.coordinator.execute(parent, "proposal", "authority", lease=held),
                ("proposal", "authority"),
            )
            self.assertEqual(borrowed, [held.fileno()])
            self.assertIs(parent._capture_owner_lock, held)
            self.assertEqual(parent.pd.subprocess.fd, held.fileno())
            self.assertEqual(self.coordinator.subprocess.fd, held.fileno())
        parent.execute.assert_called_once_with("proposal", "authority")
        self.assertIs(parent.pd.subprocess, original_pd)
        self.assertIs(self.coordinator.subprocess, original_manager)
        self.assert_released(parent)

    def test_no_lease_still_rejected(self) -> None:
        parent = fake_parent(self.lock)
        with self.assertRaisesRegex(RuntimeError, "ISAC_BOARD_LEASE_REQUIRED"):
            self.coordinator.execute(parent, "proposal", "authority", lease=None)
        with self.assertRaisesRegex(RuntimeError, "USE_LOW_TIME_CAPTURE_COORDINATOR"):
            with self.coordinator.parent_lock(parent.LOCK, None):
                pass
        parent.execute.assert_not_called()

    def test_wrong_lock_file_descriptor_rejected(self) -> None:
        parent = fake_parent(self.lock)
        with self.coordinator.board_lease(parent) as held:
            parent.LOCK = self.root / "WRONG_BOARD.lock"
            with self.assertRaisesRegex(RuntimeError, "CAPTURE_OWNER_LOCK_IDENTITY"):
                self.coordinator.execute(parent, "proposal", "authority", lease=held)
        parent.execute.assert_not_called()
        self.assert_released(parent)

    def test_local_child_inherits_board_lease_fd(self) -> None:
        parent = fake_parent(self.lock)
        code = "import os,sys; print(os.readlink('/proc/self/fd/' + sys.argv[1]))"
        with self.coordinator.board_lease(parent) as held:
            process = parent.pd.subprocess.Popen(
                [sys.executable, "-c", code, str(held.fileno())],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            stdout, stderr = process.communicate(timeout=5)
            self.assertEqual(process.returncode, 0, stderr)
            self.assertEqual(Path(stdout.strip()).resolve(), self.lock.resolve())
        self.assert_released(parent)

    def test_second_mp4_operation_cannot_own_same_board(self) -> None:
        single = fake_parent(self.lock)
        mp4 = fake_parent(self.lock)
        mp4_lease = load_module("isac_mp4_lease_test", MP4 / "resource_lease.py")
        mp4_manager = SimpleNamespace(subprocess=subprocess)
        with self.coordinator.board_lease(single):
            with self.assertRaises(BlockingIOError):
                with mp4_lease.capture_lease(mp4, mp4_manager):
                    pass
            with self.lock.open("a+") as separate:
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(separate.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.assert_released(single)
        with mp4_lease.capture_lease(mp4, mp4_manager) as held:
            with mp4_lease.parent_lock(mp4.LOCK, held):
                self.assertIs(mp4._capture_owner_lock, held)
        self.assertIsNone(mp4._capture_owner_lock)

    def test_execution_exception_releases_owner_and_proxies(self) -> None:
        parent = fake_parent(self.lock)
        original_pd = parent.pd.subprocess
        original_manager = self.coordinator.subprocess
        parent.execute.side_effect = RuntimeError("MOCK_CHILD_EXCEPTION")
        with self.assertRaisesRegex(RuntimeError, "MOCK_CHILD_EXCEPTION"):
            with self.coordinator.board_lease(parent) as held:
                self.coordinator.execute(parent, "proposal", "authority", lease=held)
        self.assertIs(parent.pd.subprocess, original_pd)
        self.assertIs(self.coordinator.subprocess, original_manager)
        self.assert_released(parent)

    def test_fault_stop_does_not_publish_success(self) -> None:
        """Exercise the real receive status gate with file-only dependencies."""
        campaign = self.root / "campaign"
        web = self.root / "web"
        campaign.mkdir()
        web.mkdir()
        batch = "HOST_ONLY_TEST_C0"
        (web / "SESSION.json").write_text(json.dumps({
            "mode": "P3_CONDUCTED", "session_id": batch,
            "acquisition_id": batch + "_C0",
        }))
        (campaign / "SESSION.json").write_text(json.dumps({
            "session_id": "BOOT_TEST", "boot": "p3", "boot_sha256": "boot-test",
            "recovery": {"confirmed": True},
        }))
        (campaign / "SESSION.json.sha.json").write_text(json.dumps({
            "path": str(campaign / "SESSION.json"),
        }))
        selected = {
            "offline_fixture": False, "boot_sha256": "boot-test",
            "slots": [{"batch_id": batch}], "budget": {"acquisition_processes": 1},
        }
        policy = ModuleType("e1_policy")

        def need(ok, reason):
            if not ok:
                raise RuntimeError(reason)

        def load(path):
            if Path(path).name == "AUTHORIZATION_INACTIVE.json":
                return {"live_execution_authorized": False}
            return json.loads(Path(path).read_text())

        def durable_create(path, value):
            path = Path(path)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x") as stream:
                json.dump(value, stream)

        policy.need = need
        policy.load = load
        policy.durable_create = durable_create
        policy.checked = lambda d: Path(d["path"])
        policy.descriptor = lambda path: {"path": str(Path(path).resolve())}
        policy.assert_no_stop = lambda *args: None
        policy.campaign_lock = lambda *args: nullcontext()
        policy.ensure_previous = lambda *args: selected["slots"][0]
        policy.claim_path = lambda root, index: root / f"CLAIM_{index}.json"
        policy.setup_for = lambda phase: {"phase": phase}
        policy.validate_authority = lambda authority: None
        policy.SETUP_CONTRACT = "HOST_ONLY_SETUP"
        parent = fake_parent(self.lock)

        def prepare(binding, adapter, output, batch_id):
            path = output / "PROPOSAL.json"
            durable_create(path, {
                "budget": selected["budget"],
                "chunks": [{"capture_root": str(self.root / "capture")}],
            })
            return path

        result = self.root / "mock_parent_result"
        result.mkdir()
        (result / "BATCH_RESULT.json").write_text(json.dumps({
            "status": "STOP_FAILED_NO_RETRY",
        }))
        parent.prepare = prepare
        parent.execute.return_value = result
        binding = ModuleType("entry_binding")
        with patch.dict(sys.modules, {
            "e1_policy": policy, "entry_binding": binding,
            "parent": parent, "capture_coordinator": self.coordinator,
        }):
            entry = load_module(
                "isac_single_entry_stop_test", SOURCE / "p3_single_entry.py"
            )
        args = SimpleNamespace(
            authorize_rf=True, campaign=campaign, session="BOOT_TEST",
            one_shot_root=web, uart_log=str(self.root / "NO_REAL_UART.log"),
        )
        from tools.helix_isac_demo import one_shot
        with patch.object(entry, "check", return_value=selected), \
                patch.object(sys, "stdin", SimpleNamespace(isatty=lambda: True)), \
                patch.object(one_shot, "wait_live_ready", return_value=None), \
                patch.object(one_shot, "source_ready_conducted") as publish:
            with self.assertRaisesRegex(RuntimeError, "ACQUISITION_STOP"):
                entry.receive(args)
        parent.execute.assert_called_once()
        publish.assert_not_called()
        self.assertTrue((campaign / "RECEIVE_CLAIM.json").is_file())
        self.assertFalse((campaign / "ISAC_SINGLE_COMPLETE.json").exists())
        stop = json.loads((campaign / "ISAC_SINGLE_STOP.json").read_text())
        self.assertEqual(stop["status"], "STOP_FAILED_NO_RETRY")
        self.assertEqual(stop["error"], "ACQUISITION_STOP")
        self.assert_released(parent)

        # A concurrent owner must fail before this campaign consumes a claim.
        competing = self.root / "competing_campaign"
        competing.mkdir()
        for name in ("SESSION.json", "SESSION.json.sha.json"):
            (competing / name).write_bytes((campaign / name).read_bytes())
        (competing / "SESSION.json.sha.json").write_text(json.dumps({
            "path": str(competing / "SESSION.json"),
        }))
        competing_args = SimpleNamespace(**vars(args))
        competing_args.campaign = competing
        with self.lock.open("a+") as owner:
            fcntl.flock(owner.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            with patch.object(entry, "check", return_value=selected), \
                    patch.object(sys, "stdin", SimpleNamespace(isatty=lambda: True)), \
                    patch.object(one_shot, "wait_live_ready", return_value=None):
                with self.assertRaises(BlockingIOError):
                    entry.receive(competing_args)
        self.assertFalse((competing / "RECEIVE_CLAIM.json").exists())
        self.assertFalse((competing / "ISAC_SINGLE_COMPLETE.json").exists())
        parent.execute.assert_called_once()

    def test_existing_mp4_p3_continuation_gate(self) -> None:
        # The 11/11 47/47 conducted receipt pins the exact coordinator and
        # lease source used in the successful run. Verify those pins rather
        # than treating a later working-tree edit as the deployed version.
        historical = REPO / "results/p3_mp4_30s_conducted_20261111_003"
        report = json.loads((historical / "report_001/REPORT.json").read_text())
        self.assertEqual([x["counts"]["PASS"] for x in report["transfers"]], [47, 47])
        self.assertTrue(all(x["status"] == "FULL_FILE_SHA_PASS_ONCE"
                            for x in report["transfers"]))
        op = historical / "operators/P3MOV_bf67d7cb66a0_A10_R1"
        policy = json.loads((op / "EXECUTION_POLICY.json").read_text())
        proposal = json.loads((op / "proposal/PROPOSAL.json").read_text())
        coordinator_pin = policy["coordinator"]
        lease_pin = next(x for x in proposal["source_pins"]
                         if x["path"].endswith("/resource_lease.py"))
        for descriptor in (coordinator_pin, lease_pin):
            path = Path(descriptor["path"])
            self.assertEqual(path.stat().st_size, descriptor["size_bytes"])
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                             descriptor["sha256"])
        self.assertEqual(hashlib.sha256((MP4 / "resource_lease.py").read_bytes()).hexdigest(),
                         lease_pin["sha256"])
        mp4 = load_module("isac_mp4_fast_coordinator_test", Path(coordinator_pin["path"]))
        control = {key: True for key in (
            "barrier_ok", "cleanup_ok", "trigger_tx_ok", "trigger_rx_ok"
        )}
        usage = {
            "processes": 1, "tx_reservations": 2, "triggerTX": 2,
            "triggerRX": 1, "observation_errors": [],
        }
        base = {
            "eligible_for_live_result": True, "offline": False,
            "control": control,
        }
        good = dict(base, classification="RX72_CAPTURE_CONTRACT_PASS")
        self.assertEqual(mp4.continuation_ok(good, usage),
                         (True, "CAPTURE_PASS_DECODE_DEFERRED"))
        timeout = dict(base, classification="TRANSPORT_FAIL", reason="timeout_no_data")
        self.assertEqual(mp4.continuation_ok(timeout, usage),
                         (True, "RECEIVE_TIMEOUT_SAVED_CONTINUE_NEXT_CHUNK_NO_RETRY"))
        fault = dict(good, control=dict(control, cleanup_ok=False))
        self.assertEqual(mp4.continuation_ok(fault, usage),
                         (False, "CONTROL_OR_CLEANUP_FAILURE"))

    def test_new_package_copies_tested_coordinator(self) -> None:
        copies = sorted(REPO.glob(
            "results/isac_p3_frame101_*/operator/capture_coordinator.py"
        ))
        if not copies:
            self.skipTest("new file-only package has not been prepared yet")
        source_sha = hashlib.sha256(
            (SOURCE / "p3_single_capture_coordinator.py").read_bytes()
        ).hexdigest()
        path = copies[-1]
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), source_sha)
        package_coord = coordinator_at(path, "isac_packaged_coordinator_test")
        parent = fake_parent(self.lock)
        parent.execute.return_value = "MOCK_EXECUTION_ONLY"
        with package_coord.board_lease(parent) as held:
            self.assertEqual(package_coord.execute(parent, "p", "a", lease=held),
                             "MOCK_EXECUTION_ONLY")
        self.assert_released(parent)


if __name__ == "__main__":
    unittest.main()
