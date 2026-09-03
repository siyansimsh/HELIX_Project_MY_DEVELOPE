// V2 deliberately reuses the already-tested V1 parser, SHA-256 implementation,
// exact contract checks, and artifact checks without changing the frozen V1
// source.  V2 adds canonical trust roots and emits a new receipt.
#define main b1_exact4900_host_runner_v1_embedded_main
#include "b1_exact4900_host_runner_v1.cpp"
#undef main

namespace {

constexpr const char* kCanonicalPolicySha256 =
    "ff9ec9f550141e6feeca3eae48e3c68ddd26c438de399845c0b5d3c805dc6ddf";
constexpr const char* kCanonicalProfileSha256 =
    "bd07043a3e1a75d01dbc0451f7169ff31c4f2dbf5b1393720a6d9f347c903f5d";
constexpr const char* kCanonicalDecoderSelfTestSha256 =
    "1760499412afdd2875771da519798c4322968802eef9ab53e15505852475d31f";
constexpr const char* kCanonicalWaveformCatalogSha256 =
    "152f4b5b0643313b6ca7d6e25b387687b25a2472ad2cb2a4eb3a4a5195f323a2";
constexpr const char* kCanonicalDecoderSha256 =
    "69e6a067c6d988cd1de6b4b1a27f8d08ddf1210160ccec742fdc7801fba1eb1d";
constexpr const char* kFrozenV1SourceSha256 =
    "81291b2ad2f8d37b474cadbb6d5b4ae485b80df160059b7f7828fabb86916c5e";
constexpr const char* kA1Exact4900Rx72xProfileId =
    "4p9_qpsk_n145_r490_bw_low_tx7_2x_rx7_2x";
constexpr const char* kA1Exact4900Rx72xProfileSha256 =
    "711b4650e13a81dbb3f49f9f10bd9630e8a4b8d27a520cc577d6f48ef96bbba9";
constexpr const char* kCanonicalSourceSsbSha256 =
    "2620454e33e4bc7fc84206564de696a17b197119245b6c4776cb0fe869f74175";
constexpr const char* kCanonicalSourceTx72xSha256 =
    "fa1fe8b1c1e3e6bc07d2633f8b6cd1363eeb3fd481eee0bdce7bd1ce90c8c42c";
constexpr const char* kCanonicalSourceMatSha256 =
    "8a371386b7c9e1258d751aedeb7b5a25ce4e886653f219aebc9b653379737262";

void require_trust_hash(const std::string& actual, const char* expected,
                        const std::string& label) {
    if (actual != expected) {
        throw std::runtime_error(
            "V2 canonical trust-anchor mismatch for " + label +
            ": binary requires " + expected + ", got " + actual);
    }
}

void validate_hard_pinned_hashes(const Evidence& evidence) {
    // These comparisons are compiled into the executable. Caller-supplied
    // paths and matching caller-supplied SHA values cannot redefine trust.
    require_trust_hash(evidence.threshold_policy.sha256,
                       kCanonicalPolicySha256, "approved policy");
    require_trust_hash(evidence.profile.sha256,
                       kCanonicalProfileSha256, "B1 profile");
    require_trust_hash(evidence.decoder_self_test.sha256,
                       kCanonicalDecoderSelfTestSha256,
                       "decoder self-test");
    require_trust_hash(evidence.waveform_catalog.sha256,
                       kCanonicalWaveformCatalogSha256,
                       "waveform catalog");
    require_trust_hash(evidence.post_decoder.sha256,
                       kCanonicalDecoderSha256, "canonical decoder");

    const fs::path frozen_v1_source = canonical_regular_file(
        fs::path(__FILE__).parent_path()
            .append("b1_exact4900_host_runner_v1.cpp")
            .string(),
        "frozen V1 implementation source");
    require_trust_hash(sha256_file(frozen_v1_source),
                       kFrozenV1SourceSha256,
                       "frozen V1 implementation source");
}

void validate_decoder_self_test(const Evidence& evidence) {
    const pt::ptree report =
        read_json(evidence.decoder_self_test.path, "decoder self-test");
    require_json(report, "schema_version", 1, "decoder self-test");
    require_json(report, "validator",
                 std::string("validate_split7_2x_analyzer"),
                 "decoder self-test");
    require_json(report, "status", std::string("PASS"),
                 "decoder self-test");
    require_json(report, "hardware_accessed", false,
                 "decoder self-test");
    require_json(report, "analyzer_sha256",
                 evidence.post_decoder.sha256, "decoder self-test");
    require_json(report, "qpsk_regression.packets", 5,
                 "decoder self-test");
    require_json(report, "qpsk_regression.crc_pass_packets", 5,
                 "decoder self-test");
    require_json(report, "qpsk_regression.wrong_bits", 0,
                 "decoder self-test");
    require_json(report, "qpsk_regression.strict_run_pass", true,
                 "decoder self-test");
    require_json(report, "qpsk_regression.channel_products", 5,
                 "decoder self-test");
    require_json(report, "qpsk_regression.overwrite_guard_pass", true,
                 "decoder self-test");
    require_json(report, "p02_construction.modulation",
                 std::string("16QAM"), "decoder self-test");
    require_json(report, "p02_construction.code_rate",
                 std::string("490/1024"), "decoder self-test");
    require_json(report, "p02_construction.transport_block_bits", 43032,
                 "decoder self-test");
    require_json(report, "p02_construction.expected_grid_bytes", 97440,
                 "decoder self-test");
    require_json(report, "p02_construction.packet_decode_evidence", false,
                 "decoder self-test");

    // The historical absolute path is descriptive only. Byte identity is the
    // authority, so relocation cannot redefine or invalidate the trust root.
    if (report.get<std::string>("analyzer_path", "").empty()) {
        throw std::runtime_error("decoder self-test analyzer_path is empty");
    }
    require_trust_hash(evidence.post_decoder.sha256,
                       kCanonicalDecoderSha256,
                       "decoder self-test analyzer bytes");

    std::vector<std::string> declared_packet_hashes;
    for (const auto& item :
         report.get_child("qpsk_regression.source_packet_sha256")) {
        declared_packet_hashes.push_back(item.second.get_value<std::string>());
    }
    if (declared_packet_hashes.size() != 5U) {
        throw std::runtime_error(
            "decoder self-test must bind exactly five QPSK source packets");
    }
    const fs::path archived_raw = evidence.decoder_self_test.path.parent_path() /
                                  "qpsk_legacy_fixture" / "raw";
    for (std::size_t i = 0; i < declared_packet_hashes.size(); ++i) {
        const fs::path packet = canonical_regular_file(
            (archived_raw / ("Packet_" + std::to_string(i) + ".bin")).string(),
            "archived decoder self-test QPSK packet");
        if (fs::file_size(packet) != 97440U) {
            throw std::runtime_error(
                "archived decoder self-test QPSK packet size mismatch");
        }
        require_trust_hash(sha256_file(packet),
                           declared_packet_hashes[i].c_str(),
                           "archived decoder self-test QPSK packet " +
                               std::to_string(i));
    }
}

const pt::ptree& unique_entry_by_string(const pt::ptree& entries,
                                        const std::string& key,
                                        const std::string& expected,
                                        const std::string& label) {
    const pt::ptree* found = nullptr;
    for (const auto& item : entries) {
        if (item.second.get<std::string>(key, "") != expected) continue;
        if (found != nullptr) {
            throw std::runtime_error("waveform catalog has duplicate " + label);
        }
        found = &item.second;
    }
    if (found == nullptr) {
        throw std::runtime_error("waveform catalog is missing " + label);
    }
    return *found;
}

void validate_catalog_file_member(const fs::path& repository_root,
                                  const pt::ptree& member,
                                  const char* expected_sha256,
                                  const std::string& label) {
    require_json(member, "sha256", std::string(expected_sha256),
                 "waveform catalog " + label);
    const fs::path path = canonical_regular_file(
        (repository_root / member.get<std::string>("path")).string(),
        "waveform catalog " + label);
    require_trust_hash(sha256_file(path), expected_sha256,
                       "waveform catalog " + label + " bytes");
}

void validate_waveform_catalog(const Evidence& evidence) {
    const pt::ptree catalog =
        read_json(evidence.waveform_catalog.path, "waveform catalog");
    require_json(catalog, "schema_version", 1, "waveform catalog");
    require_json(catalog, "scope",
                 std::string("repository n_re=145 artifacts; no waveform substitution"),
                 "waveform catalog");
    require_json(catalog, "generated_by",
                 std::string("experiments/build_waveform_catalog.py"),
                 "waveform catalog");

    const pt::ptree& bounded = catalog.get_child("bounded_bw_low_profiles");
    for (const auto& item : bounded) {
        if (item.second.get<std::string>("profile_id", "") == kProfileId) {
            throw std::runtime_error(
                "canonical catalog unexpectedly claims a direct B1-v1 profile entry");
        }
    }
    const pt::ptree& a1 = unique_entry_by_string(
        bounded, "profile_id", kA1Exact4900Rx72xProfileId,
        "canonical A1 exact-4900 RX7.2x profile entry");
    require_json(a1, "profile_sha256",
                 std::string(kA1Exact4900Rx72xProfileSha256),
                 "waveform catalog A1 profile entry");
    require_json(a1, "rf_profile", std::string("4p9-hfb-4to5"),
                 "waveform catalog A1 profile entry");
    require_json_double(a1, "center_frequency_mhz", 4900.0,
                        "waveform catalog A1 profile entry");
    require_json(a1, "bandwidth_mode", std::string("BW_MODE_LOW"),
                 "waveform catalog A1 profile entry");
    require_json(a1, "modulation", std::string("QPSK"),
                 "waveform catalog A1 profile entry");
    require_json(a1, "n_re", 145,
                 "waveform catalog A1 profile entry");
    require_json(a1, "code_rate", std::string("490/1024"),
                 "waveform catalog A1 profile entry");
    require_json(a1, "tx_split", std::string("SPLIT7_2x"),
                 "waveform catalog A1 profile entry");
    require_json(a1, "rx_split", std::string("SPLIT7_2x"),
                 "waveform catalog A1 profile entry");
    require_json(a1, "expected_rx_bytes", 97440,
                 "waveform catalog A1 profile entry");
    require_json(a1, "host_receiver.analyzer.sha256",
                 std::string(kCanonicalDecoderSha256),
                 "waveform catalog A1 profile entry");

    const fs::path repository_root = evidence.waveform_catalog.path.parent_path()
                                         .parent_path();
    const fs::path a1_profile = canonical_regular_file(
        (repository_root / a1.get<std::string>("profile_path")).string(),
        "catalog-pinned A1 profile");
    require_trust_hash(sha256_file(a1_profile),
                       kA1Exact4900Rx72xProfileSha256,
                       "catalog-pinned A1 profile bytes");

    const pt::ptree* canonical_cell = nullptr;
    for (const auto& item : catalog.get_child("cells")) {
        const pt::ptree& cell = item.second;
        if (cell.get<std::string>("artifact_class", "") == "normal_tx" &&
            cell.get<std::string>("modulation", "") == "QPSK" &&
            cell.get<int>("n_re", -1) == 145 &&
            cell.get<int>("code_rate_x1024", -1) == 490 &&
            cell.get<std::string>("tx_split", "") == "SPLIT7_2x") {
            if (canonical_cell != nullptr) {
                throw std::runtime_error(
                    "waveform catalog has duplicate canonical QPSK n145 r490 TX7.2x cells");
            }
            canonical_cell = &cell;
        }
    }
    if (canonical_cell == nullptr) {
        throw std::runtime_error(
            "waveform catalog lacks canonical QPSK n145 r490 TX7.2x cell");
    }
    validate_catalog_file_member(repository_root,
                                 canonical_cell->get_child("ssb"),
                                 kCanonicalSourceSsbSha256, "source SSB");
    validate_catalog_file_member(repository_root,
                                 canonical_cell->get_child("tx_waveform"),
                                 kCanonicalSourceTx72xSha256,
                                 "source TX7.2x waveform");
    validate_catalog_file_member(repository_root,
                                 canonical_cell->get_child("mat_reference"),
                                 kCanonicalSourceMatSha256,
                                 "source MAT reference");

    const pt::ptree profile = read_json(evidence.profile.path, "B1 profile");
    require_json(profile, "source_provenance.source_ssb_sha256",
                 std::string(kCanonicalSourceSsbSha256), "B1 profile");
    require_json(profile, "source_provenance.source_tx_sha256",
                 std::string(kCanonicalSourceTx72xSha256), "B1 profile");
    require_json(profile, "source_provenance.source_mat_sha256",
                 std::string(kCanonicalSourceMatSha256), "B1 profile");
    require_trust_hash(evidence.ssb.sha256, kCanonicalSourceSsbSha256,
                       "B1 SSB vs catalog source");
    require_trust_hash(evidence.tx.sha256, kCanonicalSourceTx72xSha256,
                       "B1 TX7.2x vs catalog source");
}

void write_receipt_v2(const Config& cfg, const Evidence& evidence) {
    const fs::path receipt = fs::absolute(value(cfg, "--receipt"));
    if (fs::exists(receipt)) {
        throw std::runtime_error("refusing to overwrite existing receipt: " +
                                 receipt.string());
    }
    if (!receipt.parent_path().empty() && !fs::exists(receipt.parent_path())) {
        throw std::runtime_error(
            "receipt parent directory must already exist: " +
            receipt.parent_path().string());
    }
    const fs::path temporary = receipt.string() + ".partial";
    if (fs::exists(temporary)) {
        throw std::runtime_error("refusing to overwrite partial receipt: " +
                                 temporary.string());
    }
    {
        std::ofstream out(temporary, std::ios::binary | std::ios::out);
        if (!out) {
            throw std::runtime_error("cannot create receipt: " + temporary.string());
        }
        out << "{\n"
            << "  \"schema_version\": 1,\n"
            << "  \"implementation_version\": 2,\n"
            << "  \"receipt_kind\": \"HELIX_B1_EXACT4900_HOST_GATE_V1\",\n"
            << "  \"status\": \"PASS_HOST_ONLY_B1_READY\",\n"
            << "  \"host_only\": true,\n"
            << "  \"dry_run\": true,\n"
            << "  \"network_access\": false,\n"
            << "  \"hardware_access\": false,\n"
            << "  \"rf_transmission\": false,\n"
            << "  \"live_authorization\": false,\n"
            << "  \"live_execution_possible\": false,\n"
            << "  \"hardware_dispatch_capability\": false,\n"
            << "  \"policy_verified_before_hardware\": true,\n"
            << "  \"protocol_id\": \"" << kProtocol << "\",\n"
            << "  \"bindings\": {\n"
            << "    \"profile_id\": \"" << kProfileId << "\",\n"
            << "    \"profile_sha256\": \"" << evidence.profile.sha256 << "\",\n"
            << "    \"policy_id\": \"exact4900_bw_low_rx7_2x_b1_thresholds_approved_v1\",\n"
            << "    \"policy_sha256\": \"" << evidence.threshold_policy.sha256 << "\",\n"
            << "    \"host_gate_runner_sha256\": \"" << evidence.runner.sha256 << "\",\n"
            << "    \"boot_sha256\": \"" << evidence.boot.sha256 << "\",\n"
            << "    \"metrics_analyzer_sha256\": \"" << evidence.metrics_analyzer.sha256 << "\",\n"
            << "    \"acceptance_analyzer_sha256\": \"" << evidence.acceptance_analyzer.sha256 << "\",\n"
            << "    \"ptrs_reference_sha256\": \"" << evidence.ptrs_reference.sha256 << "\",\n"
            << "    \"decoder_self_test_sha256\": \"" << evidence.decoder_self_test.sha256 << "\",\n"
            << "    \"waveform_catalog_sha256\": \"" << evidence.waveform_catalog.sha256 << "\",\n"
            << "    \"profile_validation_report_sha256\": \"" << evidence.profile_validation_report.sha256 << "\",\n"
            << "    \"a2_tx_off_receipt_sha256\": \"" << evidence.a2_tx_off_receipt.sha256 << "\",\n"
            << "    \"a2_tx_off_manifest_sha256\": \"" << evidence.a2_tx_off_manifest.sha256 << "\"\n"
            << "  },\n"
            << "  \"trust_anchor\": {\n"
            << "    \"status\": \"CANONICAL_HARD_PINS_VERIFIED\",\n"
            << "    \"canonical_hashes_hard_pinned_in_binary\": true,\n"
            << "    \"approved_policy_sha256\": \"" << kCanonicalPolicySha256 << "\",\n"
            << "    \"b1_profile_sha256\": \"" << kCanonicalProfileSha256 << "\",\n"
            << "    \"decoder_self_test_sha256\": \"" << kCanonicalDecoderSelfTestSha256 << "\",\n"
            << "    \"waveform_catalog_sha256\": \"" << kCanonicalWaveformCatalogSha256 << "\",\n"
            << "    \"canonical_decoder_sha256\": \"" << kCanonicalDecoderSha256 << "\",\n"
            << "    \"frozen_v1_source_sha256\": \"" << kFrozenV1SourceSha256 << "\",\n"
            << "    \"decoder_self_test_semantics_verified\": true,\n"
            << "    \"decoder_self_test_fixture_packets_verified\": 5,\n"
            << "    \"p02_packet_decode_evidence\": false,\n"
            << "    \"catalog_semantics_verified\": true,\n"
            << "    \"catalog_contains_direct_b1_profile\": false,\n"
            << "    \"catalog_binding_kind\": \"A1_EXACT_PROFILE_PLUS_CANONICAL_SOURCE_ARTIFACTS\",\n"
            << "    \"catalog_directly_binds_b1_exact_mat\": false,\n"
            << "    \"b1_exact_mat_binding_source\": \"B1_PROFILE_ONLY; CATALOG_BINDS_LEGACY_SOURCE_MAT_LINEAGE\",\n"
            << "    \"historical_a1_self_test_hash_continuity\": false,\n"
            << "    \"historical_a1_self_test_note\": \"A1 recorded 06530caf; canonical file is hard-pinned here as 17604994; history was not rewritten\",\n"
            << "    \"receipt_kind_compatibility\": \"V1_SCHEMA_KIND_RETAINED; IMPLEMENTATION_VERSION_2_ADDS_TRUST_ROOTS\"\n"
            << "  },\n"
            << "  \"attenuation\": {\n"
            << "    \"attenuation_db\": 20,\n"
            << "    \"attenuator_id\": \"" << kAttenuatorId << "\",\n"
            << "    \"owner_attested\": true\n"
            << "  },\n"
            << "  \"sequence\": {\n"
            << "    \"warmup_packets\": 1,\n"
            << "    \"measured_packets\": 5,\n"
            << "    \"max_live_process_attempts\": 1,\n"
            << "    \"require_all_packets\": true\n"
            << "  },\n"
            << "  \"contract\": {\n"
            << "    \"center_frequency_mhz\": 4900,\n"
            << "    \"bandwidth_mode\": \"BW_MODE_LOW\",\n"
            << "    \"modulation\": \"QPSK\",\n"
            << "    \"n_re\": 145,\n"
            << "    \"code_rate_x1024\": 490,\n"
            << "    \"tx_split\": \"SPLIT7_2x\",\n"
            << "    \"rx_split\": \"SPLIT7_2x\",\n"
            << "    \"rf_environment\": \"conducted\",\n"
            << "    \"attenuation_db\": 20,\n"
            << "    \"attenuator_id\": \"" << kAttenuatorId << "\",\n"
            << "    \"warmup_packets\": 1,\n"
            << "    \"measured_packets\": 5,\n"
            << "    \"require_all_packets\": true,\n"
            << "    \"expected_rx_bytes\": 97440,\n"
            << "    \"expected_udp_datagrams\": 12,\n"
            << "    \"udp_mss\": 8192,\n"
            << "    \"rfdc_program_passes\": 1,\n"
            << "    \"rfdc_settle_ms\": 100,\n"
            << "    \"rfdc_readback_required_for_future_live\": true,\n"
            << "    \"startup_rearm_reinit_reconfigure_metadata_diagnostics\": false\n"
            << "  },\n"
            << "  \"provenance\": {\n";
        write_artifact(out, "host_gate_runner", evidence.runner, true);
        write_artifact(out, "golden_boot", evidence.boot, true);
        write_artifact(out, "waveform_profile", evidence.profile, true);
        write_artifact(out, "ssb", evidence.ssb, true);
        write_artifact(out, "tx", evidence.tx, true);
        write_artifact(out, "mat_reference", evidence.mat_reference, true);
        write_artifact(out, "post_decoder", evidence.post_decoder, true);
        write_artifact(out, "metrics_analyzer", evidence.metrics_analyzer, true);
        write_artifact(out, "acceptance_analyzer",
                       evidence.acceptance_analyzer, true);
        write_artifact(out, "ptrs_reference", evidence.ptrs_reference, true);
        write_artifact(out, "decoder_self_test", evidence.decoder_self_test, true);
        write_artifact(out, "waveform_catalog", evidence.waveform_catalog, true);
        write_artifact(out, "threshold_policy", evidence.threshold_policy, true);
        write_artifact(out, "profile_validation_report",
                       evidence.profile_validation_report, true);
        write_artifact(out, "a2_tx_off_receipt",
                       evidence.a2_tx_off_receipt, true);
        write_artifact(out, "a2_tx_off_manifest",
                       evidence.a2_tx_off_manifest, false);
        out << "  },\n"
            << "  \"next_gate\": \"SEPARATE_LIVE_APPROVAL_RECEIPT_REQUIRED\",\n"
            << "  \"network_note\": \"HELIX firmware does not answer ICMP; ICMP was not attempted\"\n"
            << "}\n";
        out.flush();
        if (!out) {
            throw std::runtime_error("failed to write receipt: " + temporary.string());
        }
    }
    std::error_code ec;
    fs::rename(temporary, receipt, ec);
    if (ec) {
        throw std::runtime_error("failed to finalize receipt: " + ec.message());
    }
    std::cout << "B1_HOST_GATE_V2_PASS\n"
              << "receipt=" << receipt.string() << "\n"
              << "implementation_version=2\n"
              << "canonical_trust_anchors=true\n"
              << "live_authorization=false\n"
              << "network_access=false\n"
              << "hardware_access=false\n"
              << "rf_transmission=false\n";
}

}  // namespace

int main(int argc, char** argv) {
    try {
        const Config cfg = parse_arguments(argc, argv);
        validate_cli_contract(cfg);
        const Evidence evidence = verify_evidence(cfg, argv[0]);
        validate_hard_pinned_hashes(evidence);
        validate_profile(evidence);
        validate_policy(evidence);
        validate_decoder_self_test(evidence);
        validate_waveform_catalog(evidence);
        write_receipt_v2(cfg, evidence);
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "B1_HOST_GATE_V2_REJECT: " << ex.what() << "\n"
                  << "implementation_version=2\n"
                  << "live_authorization=false\n"
                  << "network_access=false\n"
                  << "hardware_access=false\n"
                  << "rf_transmission=false\n";
        return 2;
    }
}
