"""Fixed mainline and explicit Host source kinds."""
SAVED_RF = 'SAVED_RF_REPLAY'
SYNTHETIC_UDP = 'SYNTHETIC_UDP_LOOPBACK'
R0_ADC_REPLAY = 'R0_ADC_MODEL_REPLAY'
# P3 continuous session grids (offline emulator or physical conducted; the receipt says which).
P3_SESSION = 'P3_CONTINUOUS_SESSION'
HOST_MODES = frozenset((SAVED_RF, SYNTHETIC_UDP, P3_SESSION))
DASHBOARD_MODES = HOST_MODES | {R0_ADC_REPLAY}


def validate_phy(phy: dict):
    required = dict(active_subcarriers=1740, symbols_per_slot=14, rx_scale=1024,
                    subcarrier_spacing_khz=30, modulation='QPSK', code_rate_x1024=490,
                    tx_split='SPLIT7_2x', rx_split='SPLIT7_2x', bandwidth_mode='BW_MODE_LOW',
                    n_re=145, tbs_bytes=2688, expected_rx_bytes=97440, code_blocks=3)
    if any(phy.get(k) != v for k, v in required.items()):
        raise ValueError('capture differs from fixed QPSK/LOW/RX7.2x mainline')


def source_mode(provenance: str) -> str:
    if provenance in ('P3_CONDUCTED_RX72X', SAVED_RF):
        return SAVED_RF
    if provenance == SYNTHETIC_UDP:
        return SYNTHETIC_UDP
    if provenance == P3_SESSION:
        return P3_SESSION
    raise ValueError('unsupported capture source kind')
