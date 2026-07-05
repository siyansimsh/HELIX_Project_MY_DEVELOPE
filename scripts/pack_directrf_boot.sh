#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage:
  pack_directrf_boot.sh --fsbl FSBL.elf --app APP.elf --bit DESIGN.bit --out BOOT.bin [--pmufw PMUFW.elf] [--bif image.bif]

This helper only packages already-built artifacts with bootgen.
It does not run Vivado, export XSA, create a Vitis platform, or build the app.

Required:
  --fsbl    ZynqMP FSBL ELF
  --app     HELIX application ELF
  --bit     implemented bitstream
  --out     output BOOT.bin path

Optional:
  --pmufw   PMU firmware ELF
  --bif     output BIF path; defaults to OUT with .bif suffix
USAGE
}

fsbl=""
pmufw=""
app=""
bit=""
out=""
bif=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --fsbl)
      fsbl="${2:-}"
      shift 2
      ;;
    --pmufw)
      pmufw="${2:-}"
      shift 2
      ;;
    --app)
      app="${2:-}"
      shift 2
      ;;
    --bit)
      bit="${2:-}"
      shift 2
      ;;
    --out)
      out="${2:-}"
      shift 2
      ;;
    --bif)
      bif="${2:-}"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ -z "$fsbl" || -z "$app" || -z "$bit" || -z "$out" ]]; then
  echo "Missing required argument." >&2
  usage >&2
  exit 2
fi

for path in "$fsbl" "$app" "$bit"; do
  if [[ ! -f "$path" ]]; then
    echo "Required file not found: $path" >&2
    exit 1
  fi
done

if [[ -n "$pmufw" && ! -f "$pmufw" ]]; then
  echo "PMUFW file not found: $pmufw" >&2
  exit 1
fi

if ! command -v bootgen >/dev/null 2>&1; then
  echo "bootgen was not found in PATH. Source the Xilinx/Vitis settings64.sh first." >&2
  exit 1
fi

if [[ -z "$bif" ]]; then
  bif="${out%.*}.bif"
fi

mkdir -p "$(dirname "$out")"
mkdir -p "$(dirname "$bif")"

{
  echo "the_ROM_image:"
  echo "{"
  echo "  [bootloader, destination_cpu=a53-0] $fsbl"
  if [[ -n "$pmufw" ]]; then
    echo "  [pmufw_image] $pmufw"
  fi
  echo "  [destination_device=pl] $bit"
  echo "  [destination_cpu=a53-0] $app"
  echo "}"
} > "$bif"

bootgen -arch zynqmp -image "$bif" -w -o "$out"

echo "Generated: $out"
sha256sum "$out"
