"""Event-level boundary proposals. Neither model can read the TX scoreboard."""
from dataclasses import dataclass
import heapq

T = 123776
APERTURE = 32


@dataclass(frozen=True)
class RxDescriptor:
    arrive: int
    copies: int
    token: int


def accepted_slot(tick, rise, desc):
    # Invert the two independent positive CDC latency bounds. Reject tick
    # intervals spanning two TX ordinals rather than rounding at a crossing.
    earliest = max(rise - 5, desc.arrive - 10)
    latest = min(rise - 2, desc.arrive - 3)
    if earliest > latest:
        return None
    low = (tick - latest) // T
    high = (tick - earliest) // T
    if low == high and 0 <= low < desc.copies:
        return low
    return None


def evaluate(mode, rise, fall, candidates, phase, controls=(), desc=None, k=2,
             invalid_iq=(), previous_token=None):
    """Absolute RX timestamps. Controls are (tick, RX enabled, packet resetn).
    A2 consults only the received envelope and C. A2_center is a negative control.
    The test clock jumps between input edges and internal center/close events.
    """
    if mode not in ("A1", "A2", "A2_center"):
        raise ValueError(mode)
    use_descriptor = mode == "A1"
    cs = set(candidates)
    bad = set(invalid_iq)
    control = {t: (en, rst) for t, en, rst in controls}
    queue = list({rise, fall, *cs, *control})
    if use_descriptor and desc is not None:
        queue.append(desc.arrive)
    heapq.heapify(queue)
    last_event = None
    center = None
    hits = []
    enabled = resetn = True
    ready_from = rise + APERTURE
    last_used = -10*T
    last_ordinal = -1
    release = False
    miss = 0
    pops, closes = [], []
    while queue:
        t = heapq.heappop(queue)
        if t == last_event:
            continue
        last_event = t
        gate = rise <= t < fall
        if t in control:
            old_reset = resetn
            enabled, resetn = control[t]
            if resetn and not old_reset:
                ready_from = max(t, rise) + APERTURE
            if not enabled or not resetn:
                center, hits, miss, release = None, [], 0, False
        if not enabled or not resetn:
            continue
        if t == fall:
            if center is None or not (center < t <= center + APERTURE):
                center = None
            if mode == "A2":
                release = False
        candidate = t in cs and (t - phase) % 8 == 0 and t not in bad
        eligible = gate and t >= ready_from and t - last_used >= T
        ordinal = None
        if use_descriptor:
            desc_live = desc and desc.arrive <= t and desc.token != previous_token
            ordinal = accepted_slot(t, rise, desc) if desc_live else None
            eligible = eligible and ordinal is not None and ordinal > last_ordinal
        if center is None and candidate and eligible:
            center, hits, miss = t, [], 0
            heapq.heappush(queue, t + APERTURE)
        if center is None:
            continue
        if candidate and center-APERTURE <= t <= center+APERTURE:
            hits.append(t)
        if t == center:
            release = eligible and (t - phase) % 8 == 0 and t not in bad
            if use_descriptor and release:
                pops.append((t, t))
                last_used, last_ordinal = t, ordinal
        if t != center + APERTURE:
            continue
        closes.append((center, tuple(hits)))
        if mode != "A1" and release and hits and (gate or mode == "A2_center"):
            pops.append((center, t))
            last_used = center
        miss = 0 if hits else miss + 1
        if not gate or miss >= k:
            center = None
        else:
            center += T
            heapq.heappush(queue, center)
            heapq.heappush(queue, center+APERTURE)
        hits, release = [], False
    return pops, closes
