#!/usr/bin/env python3
"""Offline C=3 lastIn/LLR boundary discriminator.

This is deliberately an interface model, not an SD-FEC decoder model.  It
answers the narrow question left by the source audit: if the demapper ends
after two complete C=3 code blocks, can the RTL's documented zero injection
replace only third-block LLR while leaving forced filler/zero regions intact?
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


E = 14_578
PUNCTURED = 704
FILLER = 544
TAIL_ZEROS = 8_110
TOTAL = PUNCTURED + E + FILLER + TAIL_ZEROS


@dataclass(frozen=True)
class CodeBlockReceipt:
    index: int
    real_llr_bytes: int
    injected_zero_llr_bytes: int
    punctured_zero_bytes: int = PUNCTURED
    filler_bytes: int = FILLER
    tail_zero_bytes: int = TAIL_ZEROS

    @property
    def input_bytes(self) -> int:
        return (
            self.real_llr_bytes
            + self.injected_zero_llr_bytes
            + self.punctured_zero_bytes
            + self.filler_bytes
            + self.tail_zero_bytes
        )


def c3_receipt(lastin_after_real_llr_bytes: int) -> list[CodeBlockReceipt]:
    """Model the FIFO-order consequence of `lastIn`.

    Before `lastIn`, demapper-derived LLR are non-zero markers.  Afterwards,
    the checked-in RTL turns `b3_extraRe` on and writes zero LLR until rate
    recovery reaches its forced tail.  `jump_first_1` changes CB2 ordering but
    not the E-byte budget, so it does not change this conservation equation.
    """

    if not 0 <= lastin_after_real_llr_bytes <= 3 * E:
        raise ValueError(lastin_after_real_llr_bytes)
    remaining_real = lastin_after_real_llr_bytes
    receipts: list[CodeBlockReceipt] = []
    for index in range(3):
        real = min(E, remaining_real)
        remaining_real -= real
        receipts.append(
            CodeBlockReceipt(
                index=index,
                real_llr_bytes=real,
                injected_zero_llr_bytes=E - real,
            )
        )
    return receipts


def assert_rtl_boundary_is_present(repo: Path) -> None:
    rtl = (
        repo
        / "fpga/IP_REPO/5G_TESTBED/LDPC_DECODER_V2_5G_IP/src"
        / "LDPCdecoder_top_v2.vhd"
    ).read_text(encoding="utf-8")
    for required in (
        "demapperDone <= lastIn;",
        "if demapperDone = '1' then",
        "b3_extraRe <= '1';",
        'b0_valid <= "11";',
        "b0_re1 <= (others => '0');",
        "when send_zeros",
        "b3_extraRe <= '0';",
    ):
        assert required in rtl, required


def assert_receipt(receipts: list[CodeBlockReceipt]) -> None:
    for receipt in receipts:
        assert receipt.real_llr_bytes + receipt.injected_zero_llr_bytes == E
        assert receipt.input_bytes == TOTAL
        assert receipt.filler_bytes == FILLER
        assert receipt.tail_zero_bytes == TAIL_ZEROS


def main() -> None:
    repo = Path(__file__).resolve().parents[1]
    assert_rtl_boundary_is_present(repo)

    baseline = c3_receipt(3 * E)
    assert_receipt(baseline)
    assert [r.injected_zero_llr_bytes for r in baseline] == [0, 0, 0]

    # Exact CB2/CB3 data boundary: first two blocks retain all real LLR;
    # every third-block LLR byte is supplied by post-lastIn zero injection.
    cb2_boundary = c3_receipt(2 * E)
    assert_receipt(cb2_boundary)
    assert [r.real_llr_bytes for r in cb2_boundary] == [E, E, 0]
    assert [r.injected_zero_llr_bytes for r in cb2_boundary] == [0, 0, E]

    # A pulse during CB2's transmitted LLR can only affect the remaining
    # third block once two full E-byte budgets have already been consumed.
    mid_cb2 = c3_receipt(2 * E + 4096)
    assert_receipt(mid_cb2)
    assert [r.real_llr_bytes for r in mid_cb2] == [E, E, 4096]
    assert [r.injected_zero_llr_bytes for r in mid_cb2] == [0, 0, E - 4096]

    print("PASS: checked-in RTL contains the lastIn -> b3_extraRe zero-LLR path")
    print("PASS: no-last baseline real/injected LLR", [(r.real_llr_bytes, r.injected_zero_llr_bytes) for r in baseline])
    print("PASS: CB2/CB3 boundary real/injected LLR", [(r.real_llr_bytes, r.injected_zero_llr_bytes) for r in cb2_boundary])
    print("PASS: partial-CB3 real/injected LLR", [(r.real_llr_bytes, r.injected_zero_llr_bytes) for r in mid_cb2])
    print("DECISION: source-level mechanism is sufficient to localize a bad LLR payload to CB3 while preserving forced fillers; actual timing remains unmeasured")


if __name__ == "__main__":
    main()
