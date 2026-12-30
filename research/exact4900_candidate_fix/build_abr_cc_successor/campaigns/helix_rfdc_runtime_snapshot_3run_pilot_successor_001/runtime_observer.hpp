#ifndef HELIX_RFDC_RUNTIME_SNAPSHOT_SUCCESSOR_OBSERVER_HPP
#define HELIX_RFDC_RUNTIME_SNAPSHOT_SUCCESSOR_OBSERVER_HPP

#include <cstdint>
#include <filesystem>
#include <functional>
#include <string>

namespace helix_rfdc_successor {

using ReadReg32 = std::function<std::uint32_t(std::uint32_t)>;

void capture_canonical_config(
    const std::filesystem::path& output_path,
    const ReadReg32& read_reg,
    bool require_exact_4900_profile);

void capture_runtime_snapshot(
    const std::filesystem::path& output_directory,
    const std::string& label,
    const ReadReg32& read_reg);

}  // namespace helix_rfdc_successor

#endif
