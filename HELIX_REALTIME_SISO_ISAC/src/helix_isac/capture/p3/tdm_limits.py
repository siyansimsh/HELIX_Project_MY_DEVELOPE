"""Bounds shared by the single-use operator prompt and the demo scheduler."""
def limits(sensing_bursts, communication_tbs, sensing_copies, total_grids, seconds):
    if not (1 <= sensing_bursts <= 6250 and 1 <= communication_tbs <= 1024
            and sensing_copies in (16, 64) and 2 <= total_grids <= 100000 and 1 <= seconds <= 900):
        raise ValueError('invalid finite TDM budget')
    return dict(sensing_bursts=sensing_bursts, communication_tbs=communication_tbs, sensing_copies=sensing_copies,
                communication_copies=2, total_grids=total_grids, seconds=seconds)
