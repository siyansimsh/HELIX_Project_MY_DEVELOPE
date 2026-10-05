"""Read-only HTML presentation of recorded telemetry; no analysis or file I/O."""
from html import escape

from . import theme

# Ordering and human-readable labels only. Unlisted non-hidden fields remain visible.
GROUPS = (
    ("Status", (
        ("lifecycle_state", "Capture state"), ("processing_stage", "Processing stage"),
        ("decoder_artifact_state", "Decoder artifact"),
        ("displayed_packet_index", "Displayed capture index"),
        ("latest_packet_index", "Latest capture index"),
    )),
    ("Decode", (
        ("cb_crc_pass", "CB CRC"), ("tb_crc_pass", "TB CRC"), ("ber", "BER"),
        ("payload_integrity", "Payload integrity"), ("error_bit_count", "Error bits"),
        ("all_cb_crc_pass", "All CB CRC pass"),
        ("fixed_decoder_terminal_result", "Fixed decoder result"),
    )),
    ("Transport", (
        ("transport_status", "Transport state"), ("received_bytes", "Received bytes"),
        ("expected_bytes", "Expected bytes"), ("datagram_count", "Received UDP datagrams"),
        ("expected_datagrams", "Expected UDP datagrams"),
        ("capture_file_bytes", "Capture file bytes"), ("receive_duration_ms", "Receive duration (ms)"),
        ("fragmentation_completion_barrier", "Fragmentation completion barrier"),
        ("packet_complete", "Capture complete"), ("no_rx_data", "No RX data"),
        ("transport_errno", "Transport errno"), ("transport_error", "Transport error"),
    )),
    ("Signal", (
        ("dmrs_raw_normalized_correlation", "DMRS correlation — raw"),
        ("dmrs_equalized_normalized_correlation", "DMRS correlation — equalized"),
        ("evm_rms_percent", "EVM RMS (%)"), ("cfo_hz", "CFO (Hz)"),
        ("snr_star_db_unit_signal", "SNR* (dB, unit-signal estimate)"),
        ("signal_power_producer_units", "Signal power (producer units)"),
        ("noise_power_producer_units", "Noise power (producer units)"),
        ("canonical_noise_variance", "Canonical noise variance"),
        ("evm_per_symbol_percent", "EVM by symbol (%)"),
    )),
    ("RF & PHY", (
        ("rf_carrier_mhz_recorded", "Recorded carrier (MHz)"), ("bw_mode", "Bandwidth mode"),
        ("scs_khz_from_bw", "Subcarrier spacing (kHz)"), ("modulation", "Modulation"),
        ("code_rate", "Code rate"), ("n_re", "n_re"), ("active_subcarriers", "Active subcarriers"),
        ("tx_split", "TX split"), ("rx_split", "RX split"),
        ("runtime_ssb_delay", "Runtime SSB delay"), ("raw_format", "Raw format / packing"),
    )),
    ("Source & timing", (
        ("experiment_name", "Experiment"), ("capture_root", "Capture directory"),
        ("layout", "Result layout"), ("contract_source", "Contract source"),
        ("manifest_capture_status", "Manifest capture state"), ("scalar_pairing", "Scalar association"),
        ("monitor_observed_utc", "Monitor observation (UTC)"),
        ("last_data_monotonic_ns", "Last data (Host monotonic ns)"),
        ("last_data_stamp_in_retained_history_ns", "Latest retained data (Host monotonic ns)"),
        ("file_mtime_ns_not_rf_time", "File modification (ns; not RF time)"),
        ("monitor_observed_timeout_attempts", "Observed timeout attempts"),
        ("monitor_observed_malformed_attempts", "Observed malformed attempts"),
    )),
)

# Hidden only in this panel; the producer's telemetry and logs are unchanged.
HIDDEN_FIELDS = frozenset({
    "raw_sha256", "transport_sha256", "decoded_payload_sha256",
    "fixed_decoder_sha256", "canonical_channel_sha256",
    "canonical_summary_sha256", "canonical_channel_source",
})


def display(value: object) -> str:
    if value is None:
        return "N/A"
    if isinstance(value, float):
        return f"{value:.6g}"
    return str(value)


def field_text(key, value):
    """Translate explicit CRC booleans only; never infer PASS from other metrics."""
    if key in ("tb_crc_pass", "all_cb_crc_pass") and type(value) is bool:
        return "PASS" if value else "FAIL"
    if key == "cb_crc_pass" and isinstance(value, (list, tuple)) and value:
        if all(type(item) is bool for item in value):
            verdicts = ", ".join("PASS" if item else "FAIL" for item in value)
            return f"{sum(value)}/{len(value)} PASS [{verdicts}]"
    # Keep long lists, hashes and paths in full, not truncated or rounded anew.
    return display(value) if value != "" else "(empty)"


def telemetry_html(values, errors):
    """Format visible fields; artifact identities and the Errors section are hidden."""
    blocks = [f'<html><body style="font-size:13px; color:{theme.INK};">',
              '<p style="font-size:15px; margin-bottom:3px;"><b>CAPTURE TELEMETRY</b></p>',
              f'<p style="color:{theme.MUTED}; margin-top:0px; margin-bottom:12px;">'
              'Recorded Host evidence · N/A = unavailable</p>']

    def heading(number, title):
        blocks.append(f'<table width="100%" cellspacing="0" cellpadding="6"><tr>'
                      f'<td bgcolor="#eaf2fa"><b>{number:02d} · {escape(title)}</b></td></tr></table>')

    def item(key, label, value):
        text = field_text(key, value)
        color = theme.MUTED if value is None else theme.INK
        if text == "PASS":
            color = "#166044"
        elif text == "FAIL":
            color = "#a52b24"
        separator = '<br>' if len(text) > 48 or '\n' in text else ' '
        blocks.append(f'<p style="margin-top:6px; margin-bottom:7px; margin-left:8px;">'
                      f'• <b>{escape(label)}:</b>{separator}'
                      f'<span style="color:{color};">{escape(text).replace(chr(10), "<br>")}</span></p>')

    seen = set(HIDDEN_FIELDS)
    section = 0
    for title, fields in GROUPS:
        present = [(key, label) for key, label in fields if key in values]
        if not present:
            continue
        section += 1
        heading(section, title)
        for key, label in present:
            item(key, label, values[key])
            seen.add(key)
    remaining = [key for key in values if key not in seen]
    if remaining:
        section += 1
        heading(section, "Additional recorded fields")
        for key in remaining:
            item(key, key, values[key])
    heading(section + 1, "Reading notes")
    for label, text in (
        ("SNR*", "Unit-signal DM-RS estimate; not RF SNR."),
        ("Data time", "Host monotonic clock; UTC observation and file mtime are not RF timestamps."),
        ("Status", "Capture COMPLETE does not independently establish decode or payload PASS."),
    ):
        item("note", label, text)
    blocks.append('</body></html>')
    return ''.join(blocks)
