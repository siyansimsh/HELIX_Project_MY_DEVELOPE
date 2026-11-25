#!/bin/sh
# Run one A1 QEMU smoke ELF on the Xilinx ZynqMP QEMU model (A53 only, no PMU, no PL).
# Usage: run_qemu.sh <elf> <log> [seconds]   Stops at the first "A1_SIM_RESULT" line or after the timeout.
set -u
ELF=$1; LOG=$2; LIMIT=${3:-60}
V=/home/lab609/Xilinx/Vitis/2022.2/data/emulation
QEMU=$V/qemu/comp/qemu/sysroots/x86_64-petalinux-linux/usr/bin/qemu-system-aarch64
DTB=${A1_QEMU_DTB:-$V/dtbs/zynqmp/zynqmp-arm.dtb}
[ -e "$LOG" ] && { echo "refuse to overwrite $LOG"; exit 2; }
"$QEMU" -M arm-generic-fdt -hw-dtb "$DTB" -m 4G -display none -nographic -monitor none \
    -serial file:"$LOG" -serial null \
    -global xlnx,zynqmp-boot.cpu-num=0 -global xlnx,zynqmp-boot.use-pmufw=false \
    -device loader,file="$ELF",cpu-num=0 > "$LOG.qemu" 2>&1 &
PID=$!
i=0
while [ $i -lt "$LIMIT" ]; do
    sleep 1; i=$((i+1))
    grep -q "A1_SIM_RESULT" "$LOG" 2>/dev/null && break
    kill -0 $PID 2>/dev/null || break
done
kill $PID 2>/dev/null; wait $PID 2>/dev/null
echo "elapsed_s=$i"
grep -q "A1_SIM_RESULT PASS" "$LOG"
