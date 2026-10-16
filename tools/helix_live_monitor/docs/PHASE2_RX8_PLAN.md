# RX8 time-domain I/Q: finite capture view and future streaming design

As of HELIX_RX_MONITOR_RX8_REPLAY_AND_WATCH_INTEGRATION_001, finite A02 saved
capture replay/watch uses the existing `TimeDomainWindow`, FileSource worker,
history and Qt timer. `rx8.py` reuses SHA-pinned qualified parser/metrics and
validates completed run-context evidence; `rx8_view.py` renders I/Q and relative
spectrum. See the RX8 commands and limits in [README](../README.md).
RX7.2x numeric semantics and acquisition are unchanged. No new RF test or
live-load noninterference validation is implied. The broader continuous
streaming/decimation design below remains unimplemented.

```text
Authorized existing RX8 Host acquisition / saved captures
    -> continuous acquisition ownership (one receiver)
    -> bounded window selection + discontinuity metadata
    -> optional anti-alias filtering / decimation
    -> immutable TimeDomainWindow / bounded history
    -> display summaries
    -> Qt timer at 10–30 FPS
       I(t), Q(t), magnitude, FFT, PSD, RMS / peak / clipping, waterfall
```

491.52 Msps × 4 bytes/complex int16 sample is 1.96608 GB/s before overhead.
That complete stream cannot be handed to GUI rendering. This arithmetic is
a design example, not proof of available RX8 exporter bandwidth or sample rate.
Future sample rate must come from verified capture provenance; do not derive
it from the RF carrier, screen FPS, or the ADC's configured clock alone.

## Future interface requirements

`TimeDomainWindow` carries immutable IQ, verified sample rate, first sample
index when known, source provenance, optional hardware timestamp, discontinuity
flag, and decimation factor. Unknown time/index values remain None. A future
adapter must distinguish true continuous acquisition from isolated captured
slots and must never connect gaps as if they were continuous.

- Decide acquisition ownership after an RX8-specific repository contract audit.
  Prefer existing files; otherwise reuse the Host library as the sole receiver.
- Select bounded windows without blocking capture. GUI drops only display
  snapshots. Use filtered decimation for analysis; simple drawing subsampling
  must not masquerade as a valid downsampled signal or PSD.
- Specify FFT length, window function, coherent gain, sample rate, PSD units,
  and normalization explicitly. Do not label dBFS or dBm without a verified
  amplitude/full-scale or calibrated RF reference.
- RMS, peak, and clipping definitions depend on the exact signed packing and
  full-scale contract. Record channel, sample origin, discontinuities and counts.
- Test spectral tones, known noise, alias rejection, clipping, gaps, bounded
  memory, slow GUI and viewer failure entirely offline first.
- CFR sensing, range profiles, Range-Doppler and micro-Doppler require separate
  synchronization/calibration designs and acceptance criteria. They are outside
  both the implemented Phase 1 and this minimal RX8 interface.

Any later hardware work needs a separately defined task and authorization.
