"""Source template copied into an isolated P3 parent at package preparation.

This is intentionally an acquisition-only terminal.  The one-shot ISAC Host
worker handles CRC, JPEG, and CFR after the complete classified raw appears.
"""


def _isac_verified_capture(capture, chunk, session_id, timing):
    import e1_policy
    capture = Path(capture)
    result_path = capture / "RUN_RESULT.json"
    usage_path = capture / "USAGE_RECEIPT.json"
    raw_path = capture / "engine/raw/Packet_0.bin"
    require(result_path.is_file() and usage_path.is_file() and raw_path.is_file(),
            "ISAC_CAPTURE_EVIDENCE_MISSING", capture)
    result = load(result_path)
    usage = load(usage_path)
    require(result.get("classification") == "RX72_CAPTURE_CONTRACT_PASS" and
            result.get("acquisition_state") == "EXECUTED" and
            result.get("eligible_for_live_result") is True and
            result.get("offline") is False and
            result.get("run_id") == chunk["attempt_id"] and
            result.get("session_id") == session_id and
            result.get("output_root") == str(capture),
            "ISAC_ACQUISITION_CLASSIFICATION", capture)
    require(all(result.get("control", {}).get(k) is True for k in
                ("barrier_ok", "cleanup_ok", "trigger_tx_ok", "trigger_rx_ok")) and
            result.get("control", {}).get("runner_exit_code") == 0,
            "ISAC_CONTROL_STOP", capture)
    transport = result.get("transport", {})
    require(transport.get("complete") is True and
            transport.get("bytes") == 97440 and
            transport.get("datagrams") == 12 and
            transport.get("full_attempt_shape_ok") is True and
            transport.get("pcap_equals_raw") is True and
            transport.get("pcap_checksums") is True and
            transport.get("pcap_kernel_drops") == 0 and
            transport.get("unexpected_rx_endpoint_datagrams") == 0,
            "ISAC_TRANSPORT_STOP", capture)
    raw = descriptor(raw_path)
    require(raw["size_bytes"] == 97440 and raw["sha256"] == transport.get("raw_sha256"),
            "ISAC_RAW_IDENTITY", capture)
    require(all(usage.get(k) == v for k, v in
                dict(processes=1, tx_reservations=2, triggerTX=2, triggerRX=1).items()) and
            not usage.get("observation_errors"),
            "ISAC_USAGE_STOP", capture)
    p3_ok, p3_reason = e1_policy.p3_status_gate(capture)
    e1_ok, e1_reason = e1_policy.rfdc_status_gate(capture, chunk["attempt_id"], session_id)
    require(p3_ok and e1_ok and
            not any((capture / name).exists() for name in ("P3_STOP.json", "E1_STOP.json")),
            "ISAC_P3_E1_STATUS_STOP", {"p3": p3_reason, "e1": e1_reason})
    return dict(
        contract="HELIX_ISAC_SINGLE_CHUNK_RESULT_V1",
        status="ACQUISITION_RAW_READY",
        source_kind="LIVE_CONDUCTED",
        wire_index=0,
        attempt_id=chunk["attempt_id"],
        acquisition_id=chunk["attempt_id"],
        session_id=session_id,
        capture_root=str(capture),
        child_exit=0,
        classification=result["classification"],
        result=descriptor(result_path),
        raw=raw,
        run_result=descriptor(result_path),
        usage_receipt=descriptor(usage_path),
        host_timing=descriptor(timing),
        p3_status_gate={"ok": p3_ok, "reason": p3_reason},
        e1_status_gate={"ok": e1_ok, "reason": e1_reason},
        decoder_crc="PENDING_ISAC_WORKER",
        jpeg_sha256="PENDING_ISAC_WORKER",
        cfr="PENDING_ISAC_WORKER",
    )


def execute(proposal_path, authorization_path, *, preflight_only=False):
    authorization_path = Path(authorization_path).resolve()
    proposal_path = Path(proposal_path).resolve()
    authority, proposal, binding = check_authorization(proposal_path, authorization_path)
    require(len(proposal["chunks"]) == 1 and proposal["order"] == [0],
            "ISAC_SINGLE_CHUNK_ONLY", proposal_path)
    entry = child_module(binding)
    entry.host_preflight()
    with parent_lock(LOCK, _capture_owner_lock) as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        authority, proposal, binding = check_authorization(proposal_path, authorization_path)
        if preflight_only:
            return dict(status="LIVE_PREFLIGHT_PASS_NO_BOARD_COMMANDS", actual_rf_tx=0)
        root = new_root(proposal["output_root"], "live_batch")
        authorization_identity = descriptor(authorization_path)
        claim = root / "BATCH_CLAIM.json"
        claim_data = dict(
            batch_id=proposal["batch_id"],
            authorization_sha256=sha(authorization_path),
            budget=proposal["budget"],
            proposal=descriptor(proposal_path),
            chunk_run_ids={"0": proposal["chunks"][0]["attempt_id"]},
            consumed_before_board_access=True,
        )
        durable_claim(claim, claim_data)
        durable_claim(str(authorization_path) + ".consumed", claim_data)
        shutil.copyfile(authorization_path, root / "BATCH_AUTHORIZATION.json")
        context = root / "RUN_CONTEXT.json"
        put(context, dict(
            contract="HELIX_QPSK_LIVE_RUN_CONTEXT_V1",
            task_id=TASK, batch_id=proposal["batch_id"],
            application_plan=proposal["application_plan"],
            profile_contract=proposal["profile_contract"],
            acquisition_binding=proposal["acquisition_binding"],
            worker_adapter=proposal["worker_adapter"],
            batch_authorization=descriptor(root / "BATCH_AUTHORIZATION.json"),
            batch_claim=descriptor(claim),
            chunks=proposal["chunks"],
            execution_scope="LIVE_CAPTURE_CANDIDATE",
        ))
        seal(context)
        chunk = proposal["chunks"][0]
        capture = Path(chunk["capture_root"])
        timing = root / "CHUNK_0_HOST_TIMING.json"
        session = root / "CHUNK_0_AUTHORIZATION.json"
        result_path = root / "CHUNK_0_RESULT.json"
        error = None
        try:
            continuation_authorization(
                authorization_path, authorization_identity, claim,
                proposal["batch_id"], proposal["budget"],
            )
            put(session, child_session(
                authority, proposal, binding, chunk,
                authorization_path, claim, context,
            ))
            child_command = [
                sys.executable, binding["child_entry"]["path"], "execute-live",
                "--plan", chunk["plan"]["path"],
                "--session", str(session),
                "--run-id", chunk["attempt_id"],
                "--output", chunk["capture_root"],
                "--identity-receipt", chunk["identity"]["path"],
            ]
            timing_wrapper = Path(__file__).with_name("p3_capture_timing.py")
            command = [
                sys.executable, str(timing_wrapper),
                "--run-root", str(capture),
                "--receipt", str(timing),
                "--poll-ms", "20", "--", *child_command,
            ]
            put(root / "CHUNK_0_ACQUISITION.command.json",
                dict(argv=command, run_context=descriptor(context)))
            env = dict(os.environ, HELIX_MP4_LOCK_FD=str(lock.fileno()),
                       PYTHONDONTWRITEBYTECODE="1")
            with (root / "CHUNK_0_ACQUISITION.stdout").open("x") as stdout, \
                    (root / "CHUNK_0_ACQUISITION.stderr").open("x") as stderr:
                child = subprocess.run(command, cwd=REPO, env=env,
                                       pass_fds=(lock.fileno(),),
                                       stdout=stdout, stderr=stderr)
            put(root / "CHUNK_0_ACQUISITION.exit.json",
                dict(exit_code=child.returncode))
            require(child.returncode == 0, "ISAC_ACQUISITION_STOP", child.returncode)
            receipt = _isac_verified_capture(
                capture, chunk, authority["session_id"], timing,
            )
            put(result_path, receipt)
            put(root / "BATCH_RESULT.json", dict(
                contract="HELIX_ISAC_SINGLE_BATCH_RESULT_V1",
                status="ACQUISITION_RAW_READY",
                batch_id=proposal["batch_id"],
                acquisition_id=chunk["attempt_id"],
                chunk_result=descriptor(result_path),
                raw=receipt["raw"],
                no_retry=True,
                jpeg_decode="PENDING_ISAC_WORKER",
                rf_tx_reservations=2,
            ))
        except BaseException:
            error = traceback.format_exc()
            (root / "python_traceback.txt").write_text(error)
            put(root / "BATCH_RESULT.json", dict(
                contract="HELIX_ISAC_SINGLE_BATCH_RESULT_V1",
                status="STOP_FAILED_NO_RETRY", batch_id=proposal["batch_id"],
                acquisition_id=chunk["attempt_id"], error=error,
                no_retry=True,
                capture_root=str(capture),
                usage_receipt=descriptor(capture / "USAGE_RECEIPT.json")
                    if (capture / "USAGE_RECEIPT.json").is_file() else None,
                host_timing=descriptor(timing) if timing.is_file() else None,
            ))
        require(error is None, "ISAC_BATCH_STOP", error)
        return root
