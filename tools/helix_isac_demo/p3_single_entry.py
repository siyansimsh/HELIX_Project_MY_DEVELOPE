"""Source template for the isolated, one-slot conducted ISAC operator entry.

The generated copy lives beside the isolated P3 parent.  Preparation is
file-only.  The only command that can reach the board is receive, after a
separate current-session field attestation and fresh single-use RF authority.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys
import traceback
import uuid

HERE = Path(__file__).resolve().parent
REPO = Path("/home/lab609/HELIX_Project_My_Develope")
sys.path[:0] = [str(REPO), str(HERE), str(REPO / "scripts")]
import e1_policy as policy
import entry_binding as binding
import parent
import capture_coordinator


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def need(ok, reason: str) -> None:
    policy.need(ok, reason)


@contextmanager
def record_claimed_stop(campaign: Path, session_id: str, batch_id: str):
    """Leave a terminal Host receipt if a consumed receive fails anywhere."""
    try:
        yield
    except BaseException as error:
        claim = campaign / "RECEIVE_CLAIM.json"
        stop = campaign / "ISAC_SINGLE_STOP.json"
        if claim.is_file() and not (campaign / "ISAC_SINGLE_COMPLETE.json").exists() and not stop.exists():
            failure = {
                "contract": "HELIX_ISAC_SINGLE_STOP_V1",
                "status": "STOP_FAILED_NO_RETRY",
                "session_id": session_id,
                "batch_id": batch_id,
                "receive_claim": policy.descriptor(claim),
                "error_type": type(error).__name__,
                "error": str(error),
                "traceback": traceback.format_exc(),
                "rf_accounting": "SEE_CHILD_OR_PARENT_RECEIPTS_IF_STARTED",
                "utc": now(),
            }
            try:
                policy.durable_create(stop, failure)
            except Exception as receipt_error:
                print(f"ISAC_STOP_RECEIPT_WRITE_FAILED: {receipt_error}", file=sys.stderr)
        raise


def check(campaign: Path | None = None) -> dict | None:
    binding.check_all()
    runner = HERE / "acquisition_001/build/mp4_runner"
    need(runner.is_file() and bool(runner.stat().st_mode & 0o111) and
         os.access(runner, os.X_OK), "P3_RUNNER_EXECUTABLE_MODE")
    acquired = binding.validate_binding(HERE / "acquisition_001/BINDING.json")
    need(acquired["total_chunks"] == 1 and acquired["order"] == [0],
         "ONE_CHUNK_BINDING")
    package = policy.load(HERE / "fast_movie/FAST_PACKAGE.json")
    need(package["contract"] == "HELIX_ISAC_P3_SINGLE_OPERATOR_PACKAGE_V1" and
         package["acquisition_binding"] == policy.descriptor(
             HERE / "acquisition_001/BINDING.json") and
         package["binary"] == binding.identity()["binary"],
         "SINGLE_PACKAGE_IDENTITY")
    if campaign is None:
        return None
    return policy.campaign(campaign / "CAMPAIGN.json")


def prepare(campaign: Path) -> None:
    check()
    campaign = campaign.resolve()
    need(not campaign.exists(), "CAMPAIGN_EXISTS")
    campaign.mkdir(parents=True)
    identity = binding.identity()
    name = "P3ISAC_" + uuid.uuid4().hex[:12]
    value = {
        "contract": policy.CAMPAIGN_CONTRACT,
        "campaign_id": name,
        "version": binding.VERSION,
        "candidate": identity["candidate"],
        "boot_sha256": identity["boot_image"]["sha256"],
        "package": policy.descriptor(HERE / "fast_movie/FAST_PACKAGE.json"),
        "binary": identity["binary"],
        "slots": policy.schedule(name, 1),
        "budget": policy.total_budget(1),
        "transfers": 1,
        "scope": "P3_ISAC_SINGLE_CONDUCTED_ONLY",
        "paired_comparison": False,
        "campaign_root": str(campaign),
        "offline_fixture": False,
        "execution_authorized": False,
        "hardware_accessed": False,
        "actual_TX": 0,
        "prepared_utc": now(),
    }
    policy.durable_create(campaign / "CAMPAIGN.json", value)
    (campaign / "CAMPAIGN.json.sha256").write_text(
        policy.digest(campaign / "CAMPAIGN.json") + "\n"
    )
    check(campaign)
    print("ISAC_SINGLE_CAMPAIGN_PREPARED_NO_RF", campaign)


def confirm_board(args: argparse.Namespace) -> None:
    campaign = args.campaign.resolve()
    selected = check(campaign)
    need(selected is not None and not selected["offline_fixture"],
         "CAMPAIGN")
    policy.assert_no_stop(campaign, selected)
    need(not (campaign / "SESSION.json").exists() and
         not (campaign / "RECEIVE_CLAIM.json").exists(),
         "SESSION_OR_RECEIVE_ALREADY_CLAIMED")
    need(args.boot_sha == binding.identity()["boot_image"]["sha256"],
         "BOOT_SHA_MISMATCH")
    need(policy.valid_session(args.session), "CURRENT_SESSION_REQUIRED")
    need(args.conducted and args.tx_pad_db == 10 and
         args.rx_added_pad_db == 0 and args.total_attenuation_db == 10,
         "CONDUCTED_10DB_SETUP")
    need(all((args.physical_confirmed, args.tx_stopped,
              args.exclusive_board, args.network_uart_ready)),
         "FIELD_CONFIRMATION_REQUIRED")
    evidence = policy.descriptor(args.recovery_evidence)
    record = policy.load(args.recovery_evidence)
    need(record.get("session_id") == args.session and
         record.get("boot_sha256") == args.boot_sha and
         record.get("operator_confirmed_current_session") is True,
         "RECOVERY_EVIDENCE_SESSION")
    if args.recovery_method == "authorized-power-cycle":
        need(record.get("power_cycle_completed") is True and
             bool(record.get("boot_time_local")), "POWER_CYCLE_EVIDENCE")
    else:
        previous = Path(record["completed_campaign"]).resolve()
        need(not (previous / "STOP.json").exists() and
             not (previous / "P3_STOP.json").exists(),
             "PRIOR_SESSION_STOPPED")
        old_session = policy.load(previous / "SESSION.json")
        need(old_session.get("session_id") == args.session and
             old_session.get("boot_sha256") == args.boot_sha,
             "PRIOR_BOOT_SESSION_MISMATCH")
        done_path = next((previous / n for n in
                          ("DIAGNOSTIC_COMPLETE.json", "MOVIE_COMPLETE.json",
                           "ISAC_SINGLE_COMPLETE.json")
                          if (previous / n).is_file()), None)
        need(done_path is not None, "PRIOR_COMPLETION")
        completed = policy.load(done_path)
        need(completed.get("session_id") == args.session,
             "PRIOR_COMPLETE_SESSION_MISMATCH")
        if done_path.name == "ISAC_SINGLE_COMPLETE.json":
            need(completed.get("status") == "ACQUISITION_RAW_READY",
                 "PRIOR_SINGLE_STATUS")
            prior_result = policy.load(policy.checked(completed["chunk_result"]))
            need(prior_result.get("status") == "ACQUISITION_RAW_READY" and
                 prior_result.get("p3_status_gate", {}).get("ok") is True and
                 prior_result.get("e1_status_gate", {}).get("ok") is True,
                 "PRIOR_SINGLE_EVIDENCE")
        else:
            need(completed.get("counts", {}).get("CONTROL_OR_EVIDENCE_STOP", 0) == 0,
                 "PRIOR_CONTROL_STOP")
    session = {
        "session_id": args.session, "boot": binding.VERSION,
        "boot_sha256": args.boot_sha, "candidate": binding.identity()["candidate"],
        "e1_setup": policy.setup_for("A10"), "recorded_utc": now(),
        "source": "OPERATOR_FIELD_AND_DEPLOYMENT_ATTESTATION",
        "hardware_read": False, "rf_authorized": False,
        "physical_confirmed": True, "tx_stopped": True,
        "exclusive_board": True, "network_uart_ready": True,
        "recovery": {"method": args.recovery_method, "confirmed": True,
                     "evidence": evidence},
        "scope": "P3_ISAC_SINGLE_CONDUCTED_ONLY",
        "paired_comparison": False,
    }
    policy.durable_create(campaign / "SESSION.json", session)
    policy.durable_create(campaign / "SESSION.json.sha.json",
                          policy.descriptor(campaign / "SESSION.json"))
    print("ISAC_SINGLE_FIELD_ATTESTATION_SAVED_NO_RF", campaign)


def receive(args: argparse.Namespace) -> None:
    need(args.authorize_rf, "EXPLICIT_RF_COMMAND_REQUIRED")
    need(sys.stdin.isatty(), "NATIVE_TERMINAL_REQUIRED")
    campaign = args.campaign.resolve()
    selected = check(campaign)
    need(selected is not None and not selected["offline_fixture"], "CAMPAIGN")
    policy.assert_no_stop(campaign, selected)
    from tools.helix_isac_demo import one_shot
    web_root = args.one_shot_root.resolve(strict=True)
    web_session = one_shot.load(web_root / "SESSION.json")
    slot_batch = selected["slots"][0]["batch_id"]
    need(web_session.get("mode") == "P3_CONDUCTED" and
         web_session.get("session_id") == slot_batch and
         web_session.get("acquisition_id") == slot_batch + "_C0",
         "ONE_SHOT_SESSION_BATCH_ID")
    # The web service and persistent MATLAB worker must be warm before a
    # receive claim or any board process is created.
    one_shot.wait_live_ready(web_root, web_session)
    session_path = policy.checked(
        policy.load(campaign / "SESSION.json.sha.json")
    )
    session = policy.load(session_path)
    need(session["session_id"] == args.session and
         session["boot"] == "p3" and
         session["boot_sha256"] == selected["boot_sha256"] and
         session["recovery"]["confirmed"] is True,
         "CURRENT_SESSION_CHANGED")
    need(not (campaign / "RECEIVE_CLAIM.json").exists(), "RECEIVE_CONSUMED")
    # The same P3 lease helper used by the working MP4 coordinator must own
    # the canonical board lock before a single-use receive claim is consumed.
    with record_claimed_stop(campaign, args.session, slot_batch), \
            policy.campaign_lock(campaign), \
            capture_coordinator.board_lease(parent) as board_lock:
        slot = policy.ensure_previous(campaign, 0)
        policy.durable_create(campaign / "RECEIVE_CLAIM.json", {
            "session": args.session, "budget": selected["budget"],
            "consumed_before_board_access": True, "utc": now(),
        })
        claim = {
            "slot": 0, "phase": "A10", "replicate": 1,
            "batch_id": slot["batch_id"],
            "campaign": policy.descriptor(campaign / "CAMPAIGN.json"),
            "e1_setup": policy.setup_for("A10"),
            "session_id": args.session,
            "consumed_before_board_access": True, "utc": now(),
        }
        claim_path = policy.claim_path(campaign, 0)
        policy.durable_create(claim_path, claim)
        root = campaign / "operators" / slot["batch_id"]
        root.mkdir(parents=True)
        proposal = parent.prepare(
            HERE / "acquisition_001/BINDING.json",
            REPO / "research/HELIX_MP4_QPSK_THREE_CHUNK_PSS_LIVE_001/"
                   "worker_adapter_001/SOURCE_IDENTITY.json",
            root / "proposal", slot["batch_id"],
        )
        proposal_value = policy.load(proposal)
        physical = {
            "contract": policy.SETUP_CONTRACT, "mode": "CONDUCTED",
            "e1_setup": claim["e1_setup"],
            "actual_external_attenuation_db": 10,
            "physical_confirmed": True, "tx_stopped_for_rewire": True,
            "session_id": args.session, "recorded_utc": now(),
        }
        policy.durable_create(root / "CURRENT_PHYSICAL_SETUP.json", physical)
        policy.durable_create(root / "USER_APPROVAL_RECORD.json", {
            "source": "DIRECT_NATIVE_OPERATOR_COMMAND",
            "argv": sys.argv, "recorded_utc": now(),
            "session": args.session, "budget": proposal_value["budget"],
            "semantics": "One frame-101 conducted P3 acquisition; no retry.",
        })
        approval = policy.load(root / "proposal/AUTHORIZATION_INACTIVE.json")
        approval.update(
            live_execution_authorized=True,
            status="LIVE_AUTHORIZED_SINGLE_JPEG",
            session_id=args.session,
            operator=os.environ.get("USER", "lab609"),
            expires_utc=(datetime.now(timezone.utc) + timedelta(hours=2)).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            ),
            uart_log=args.uart_log,
            physical_setup=policy.descriptor(root / "CURRENT_PHYSICAL_SETUP.json"),
            e1_setup=claim["e1_setup"],
            e1_campaign=claim["campaign"],
            e1_slot_claim=policy.descriptor(claim_path),
            e1_slot=0,
            package=policy.descriptor(HERE / "fast_movie/FAST_PACKAGE.json"),
            user_approval=policy.descriptor(root / "USER_APPROVAL_RECORD.json"),
            boot_identity_confirmed=True,
            e1_physical_setup_confirmed=True,
            board_exclusive=True,
            dedicated_network_ready=True,
            uart_ready=True,
        )
        policy.validate_authority(approval)
        authority_path = root / "AUTHORIZATION_APPROVED.json"
        policy.durable_create(authority_path, approval)
        result_root = capture_coordinator.execute(
            parent, proposal, authority_path, lease=board_lock
        )
        batch = policy.load(result_root / "BATCH_RESULT.json")
        need(batch["status"] == "ACQUISITION_RAW_READY", "ACQUISITION_STOP")
        capture_root = Path(proposal_value["chunks"][0]["capture_root"])
        published = one_shot.source_ready_conducted(
            web_root, capture_root, result_root / "CHUNK_0_RESULT.json"
        )
        policy.durable_create(campaign / "ISAC_SINGLE_COMPLETE.json", {
            "status": "ACQUISITION_RAW_READY",
            "session_id": args.session,
            "acquisition_id": batch["acquisition_id"],
            "batch_result": policy.descriptor(result_root / "BATCH_RESULT.json"),
            "chunk_result": batch["chunk_result"],
            "one_shot_source_ready": policy.descriptor(published),
            "actual_acquisitions": 1,
            "actual_tx_reservations": 2,
            "jpeg_decode": "PENDING_ISAC_WORKER",
            "utc": now(),
        })
        print(result_root / "CHUNK_0_RESULT.json")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    check_p = sub.add_parser("check")
    check_p.add_argument("--campaign", type=Path)
    prepare_p = sub.add_parser("prepare")
    prepare_p.add_argument("--campaign", type=Path, required=True)
    confirm_p = sub.add_parser("confirm-board")
    confirm_p.add_argument("--campaign", type=Path, required=True)
    confirm_p.add_argument("--session", required=True)
    confirm_p.add_argument("--boot-sha", required=True)
    confirm_p.add_argument("--tx-pad-db", type=int, required=True)
    confirm_p.add_argument("--rx-added-pad-db", type=int, required=True)
    confirm_p.add_argument("--total-attenuation-db", type=int, required=True)
    for flag in ("conducted", "physical-confirmed", "tx-stopped",
                 "exclusive-board", "network-uart-ready"):
        confirm_p.add_argument("--" + flag, action="store_true", required=True)
    confirm_p.add_argument("--recovery-method",
                           choices=("authorized-power-cycle",
                                    "completed-session-continuation"),
                           required=True)
    confirm_p.add_argument("--recovery-evidence", type=Path, required=True)
    receive_p = sub.add_parser("receive")
    receive_p.add_argument("--campaign", type=Path, required=True)
    receive_p.add_argument("--session", required=True)
    receive_p.add_argument("--uart-log", required=True)
    receive_p.add_argument("--one-shot-root", type=Path, required=True)
    receive_p.add_argument("--authorize-rf", action="store_true", required=True)
    args = parser.parse_args()
    if args.command == "check":
        check(args.campaign.resolve() if args.campaign else None)
        print("ISAC_SINGLE_ENTRY_CHECK_PASS_NO_RF")
    elif args.command == "prepare":
        prepare(args.campaign)
    elif args.command == "confirm-board":
        confirm_board(args)
    else:
        receive(args)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError) as error:
        print("ISAC_STOP_NO_RETRY:", error, file=sys.stderr)
        raise SystemExit(2)
