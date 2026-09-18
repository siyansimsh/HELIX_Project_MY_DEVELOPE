# P0 Chunk 0 / Chunk 2 position-swap diagnostic

## Outcome

The failure follows the **first measured sequence position**, not the Chunk 0
waveform identity.

The transmitted measured mapping was `[2, 1, 0, 3, 4]`: `Packet_0.bin`
captured Chunk 2, while `Packet_2.bin` captured Chunk 0. Chunk 2 failed in the
first measured position, whereas Chunk 0 passed NR CRC and matched its
canonical 2,688-byte TB exactly in the third measured position.

This diagnostic is not a P0 strict PASS because one of the five measured TBs
failed NR CRC. The frozen standard attempt-to-chunk invariant was not relaxed,
and anti-copy assembly was not run.

## Packet results

| Capture position | Expected wire identity | Transport | NR CRC | Exact decoded TB |
|---|---:|---:|---:|---:|
| `Priming.bin` | Priming | complete | PASS | yes |
| `Packet_0.bin` | Chunk 2 | complete | FAIL (all three CBs) | no |
| `Packet_1.bin` | Chunk 1 | complete | PASS | yes |
| `Packet_2.bin` | Chunk 0 | complete | PASS | yes |
| `Packet_3.bin` | Chunk 3 | complete | PASS | yes |
| `Packet_4.bin` | Chunk 4 | complete | PASS | yes |

Transport was Priming `1/1` and measured `5/5`, with 2,904 bytes per capture.
There was no socket overflow, NIC RX drop, NIC RX error, or partial capture.
The configured 10 ms initial RX settle was observed as 10,587,047 ns from RX
enable return to Priming TX start.

## Interpretation

Across the earlier original-order runs, Chunk 0 repeatedly failed in
`Packet_0`. After exchanging only Chunk 0 and Chunk 2 TX positions, Chunk 0
became bit-exact at `Packet_2`, and the otherwise stable Chunk 2 failed at
`Packet_0`. This isolates the persistent fault to the first measured
acquisition / Priming-to-data transition boundary rather than application
payload, wire protocol, Chunk 0 LDPC codeword, or waveform artifact.

No additional RF transmission was performed after this single authorized
diagnostic.
