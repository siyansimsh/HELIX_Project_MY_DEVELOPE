#!/bin/sh
# Host unit tests for A1. Usage: run_host_tests.sh <out_dir>   (out_dir must not exist)
# Builds with the host gcc from firmware/a1/app/src and the read-only main-line v8 component.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
SRC=$HERE/../../app/src
V8=$HERE/../../../../src/helix_isac/transport/native
OUT=$1
[ -e "$OUT" ] && { echo "refuse to reuse $OUT"; exit 2; }
mkdir -p "$OUT"
CFLAGS="-std=c11 -Wall -Wextra -Werror -O1 -g -I$HERE -I$HERE/stubs -I$SRC -I$V8"
fail=0
gcc $CFLAGS -o "$OUT/test_owner" "$HERE/test_owner.c" "$HERE/model.c" "$SRC/a1_wd_owner.c" "$SRC/a1_pfs1.c" \
    "$V8/ps_emergency_gpio.c" > "$OUT/build_owner.log" 2>&1 || { echo "BUILD FAIL test_owner"; cat "$OUT/build_owner.log"; exit 1; }
gcc -std=c11 -Wall -O1 -I$HERE/stubs -I$SRC -Dprintf=printf -o "$OUT/test_gpio_mask" "$HERE/test_gpio_mask.c" "$SRC/gpio_driver.c" \
    > "$OUT/build_gpio.log" 2>&1 || { echo "BUILD FAIL test_gpio_mask"; cat "$OUT/build_gpio.log"; exit 1; }
for c in $("$OUT/test_owner" --list); do
    "$OUT/test_owner" "$c" >> "$OUT/results.txt" 2>&1 || fail=1
done
"$OUT/test_gpio_mask" >> "$OUT/results.txt" 2>&1 || fail=1
for neg in compile_fail_pfs1 compile_fail_budget; do
    if gcc $CFLAGS -c -o "$OUT/$neg.o" "$HERE/$neg.c" > "$OUT/$neg.log" 2>&1; then
        echo "FAIL $neg (compiled but must not)" >> "$OUT/results.txt"; fail=1
    else
        echo "PASS $neg (rejected at compile time)" >> "$OUT/results.txt"
    fi
done
if gcc $CFLAGS -c -o "$OUT/compile_ok_pfs1.o" "$HERE/compile_ok_pfs1.c" > "$OUT/compile_ok_pfs1.log" 2>&1; then
    echo "PASS compile_ok_pfs1" >> "$OUT/results.txt"
else
    echo "FAIL compile_ok_pfs1" >> "$OUT/results.txt"; fail=1
fi
cat "$OUT/results.txt"
echo "PASS=$(grep -c '^PASS' "$OUT/results.txt") FAIL=$(grep -c '^FAIL' "$OUT/results.txt")"
exit $fail
