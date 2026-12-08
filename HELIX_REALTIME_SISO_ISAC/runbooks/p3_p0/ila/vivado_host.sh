#!/bin/bash
# Capture the operator's Host environment before the vendor launcher changes it.
set -eu
private_dir=$(/usr/bin/mktemp -d /tmp/claude-ila-host-XXXXXXXX)
trap '/usr/bin/rm -f -- "$private_dir/host.env0"; /usr/bin/rmdir -- "$private_dir"' EXIT
(umask 077; /usr/bin/env -0 > "$private_dir/host.env0")
export P3_ILA_HOST_ENV="$private_dir/host.env0"
/home/lab609/Xilinx/Vivado/2022.2/bin/vivado "$@"
