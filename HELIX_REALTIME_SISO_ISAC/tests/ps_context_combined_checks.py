"""One HSC/HFS/HMS owner: retained SDK TX and fresh native Context RX controls."""
import ctypes as C
from pathlib import Path
import sys

from helix_isac.storage import atomic_bytes, atomic_json, checked, descriptor, load
from helix_isac.transport.control_rx_ingress import frame, xgmii
from dma0_rtl_checks import main
from tx_continuous_dsp_checks import ContinuousActor, ContinuousBridge
from wire_event_checks import diagnostic
import register_rpc_checks as rpc


class CombinedBridge(ContinuousBridge):
    control_source = None

    def access(self, kind, offset=0, value=0):
        assert kind not in (5, 14, 15, 131, 132), 'legacy finish/direct RX start/fault paths are not combined-model controls'
        ack = None
        if (kind, offset, value) == (2, 32, 5):
            assert self.control_source is not None
            ack = diagnostic(self.lib, self.control_source)
        result = super().access(kind, offset, value)
        row = self.rows[-1]
        status = row['model_status']
        assert status['unknown_fault_state'] == 0, status
        assert all(status[key] == '00000000' for key in [
            'session_faults_hex', 'source_faults_hex', 'context_faults_hex', 'mac_rx_status_faults_hex']), status
        if ack is not None:
            row['control_before_ack'] = ack
        return result

    def wait(self, path):
        # Retain all qualified parent policies, including the long callback91
        # loader settle. Only the new two-chain completion wait is added here.
        if getattr(self, 'waiting_kind', None) != 134:
            return super().wait(path)
        import time
        deadline = time.monotonic() + 1800
        while not path.exists():
            if (self.work / 'BRIDGE_EXIT').exists() or (self.root / 'STOP_REQUEST.json').exists():
                raise InterruptedError('combined native/DSP model stopped')
            if time.monotonic() >= deadline:
                raise TimeoutError(str(path))
            time.sleep(.0005)


class CombinedActor(ContinuousActor):
    def __init__(self, *args):
        self.rpc_jobs = []
        self.rx_banks = []
        self.ascii_replies = []
        self.last_sent_command = None
        super().__init__(*args)

    def send(self, payload):
        pin = super().send(payload)
        self.last_sent_command = dict(payload_hex=payload.hex(), wire=pin)
        return pin

    def retire_ascii(self, value):
        ticket, tx_sequence = self.info(8, 9)
        actual = C.string_at(self.lib.hjd_buffer(self.bridge.fixture, 1), 4)
        assert actual == value.to_bytes(4, 'little')
        bank = super().retire_ascii(value)
        ordinal = len(self.ascii_replies) + 1
        assert bank['retired'] == ordinal - 1 and bank['delivered'] == 1
        path = self.root / 'native_reply_records' / f'ASCII_{ordinal:04d}.json'
        record = dict(ordinal=ordinal, rx_ticket=ticket, global_tx_sequence=tx_sequence,
            command=self.last_sent_command, actual_c_payload_hex=actual.hex(),
            actual_hle_before_ack=bank, completed_native_serial=self.bridge.serial)
        atomic_json(path, record)
        self.ascii_replies.append(dict(record, record=descriptor(path)))
        return bank

    def read_register(self, address):
        # RXM1 may add complete frames or leave an in-flight MAC suffix here.
        # Record actual C/HLE identities now; the terminal analyzer binds the
        # entire AXIS/MAC stream by owner ordinal, never by adjacent timestamps.
        raw = f'readReg {address}\n'.encode()
        first = self.bridge.serial + 1
        assert self.arm() == 0
        ticket = self.info(8)[0]
        self.wire_inputs.append(self.send(raw))
        received, pin = self.received(ticket)
        assert received == raw
        assert self.step() == 0 and self.info(2, 12) == [3, 4]
        actual = C.string_at(self.lib.hjd_buffer(self.bridge.fixture, 1), 4)
        value = int.from_bytes(actual, 'little')
        bank = self.retire_ascii(value)
        record = self.ascii_replies[-1]
        return value, dict(rx_ticket=ticket, global_tx_sequence=record['global_tx_sequence'],
            actual_c_tx_payload_hex=actual.hex(), actual_hle_bank=bank,
            actual_reply_record=record['record'], received=pin,
            first_native_serial=first, last_native_serial=self.bridge.serial,
            terminal_mac_owner_binding_required=True)

    def prefix(self, control):
        self.control_source = self.bridge.control_source = control
        first = self.bridge.serial + 1
        super().prefix(control)
        request = self.root / 'fresh/HRC_1.bin'
        packed = self.root / 'fresh/HRT_1.bin'
        self.rpc_jobs.append(dict(job=1, op=1, window=1, offset=20, value=0,
            request=descriptor(request), ethernet=descriptor(self.root / 'fresh/HRC_WIRE_1.bin'),
            packed=descriptor(packed), rx_ticket=1, global_tx_sequence=1,
            actual_ps_dma=descriptor(self.bridge.work / 'PS_DMA_RX_1.hex'),
            hra_data=0x46434731, expected_data=0x46434731,
            first_row=first, last_row=self.bridge.serial,
            source_after_retirement=diagnostic(self.lib, control)))

    def control(self, op, window, offset, value=0, expected=None):
        job = len(self.rpc_jobs) + 1
        first = self.bridge.serial + 1
        request = rpc.request(instance=100, session=202, transaction=job, op=op,
            window=window, offset=offset, value=value, strobe=15 if op == 2 else 0)
        wire = frame(request, identification=job)
        words = xgmii(wire)
        rp, wp = self.root / f'fresh/HRC_{job}.bin', self.root / f'fresh/ETHERNET_{job}.bin'
        atomic_bytes(rp, request)
        atomic_bytes(wp, wire)
        atomic_bytes(self.bridge.work / f'NATIVE_RX_{job}.hex',
            ''.join(f'{ctrl:02x}{data:016x}\n' for data, ctrl in words).encode())
        assert self.arm() == 0
        ticket = self.info(8)[0]
        assert self.bridge.access(6, job, len(words)) == (ticket, 0)
        envelope, ps_dma = self.received(ticket)
        assert len(envelope) == 96 and envelope[:8] == b'HRE1\1\0\1\0'
        assert envelope[32:] == request and int.from_bytes(envelope[8:16], 'little') == job
        assert self.step() == 0 and self.info(2, 12) == [3, 96]
        packed = C.string_at(self.lib.hjd_buffer(self.bridge.fixture, 1), 96)
        hra = rpc.WIRE.unpack(packed[32:])
        assert packed[:8] == b'HRT1\1\0\1\0' and int.from_bytes(packed[8:16], 'little') == job
        assert hra[2:8] == rpc.WIRE.unpack(request)[2:8] and hra[9:12] == (0, 0, 3)
        assert expected is None or hra[8] == expected, (job, hra[8], expected)
        tx_sequence = self.info(9)[0]
        pp = self.root / f'fresh/HRT_{job}.bin'
        atomic_bytes(pp, packed)
        atomic_bytes(self.bridge.work / f'NATIVE_HRT_{job}.hex',
            ''.join(f'{int.from_bytes(packed[i:i+8], "little"):016x}\n' for i in range(0, 96, 8)).encode())
        assert self.bridge.access(3, job) == (12, 0)
        for _ in range(16):
            assert self.step() == 0
            source = diagnostic(self.lib, self.control_source)
            if source['delivered']:
                break
        assert source['delivered'] == 1
        self.tx_complete()
        source = diagnostic(self.lib, self.control_source)
        assert source['retired'] == job
        self.rpc_jobs.append(dict(job=job, op=op, window=window, offset=offset, value=value,
            request=descriptor(rp), ethernet=descriptor(wp), packed=descriptor(pp),
            rx_ticket=ticket, global_tx_sequence=tx_sequence, actual_ps_dma=ps_dma,
            hra_data=hra[8], expected_data=expected, first_row=first, last_row=self.bridge.serial,
            source_after_retirement=source, wire_observed_before_fake_tx_ioc=True))
        return hra[8]

    def receiver_command(self, cookie, operation, ticket=0, before_release=None):
        for offset, value in [(16, cookie), (20, 0), (24, 0x202), (28, 0x55667788),
                (32, ticket), (36, 0), (40, operation)]:
            self.control(2, 2, offset, value)
        for _ in range(512):
            if self.control(1, 2, 8) & 2:
                break
        else:
            raise AssertionError('RX bank not ready within bounded native polls')
        bank = [self.control(1, 2, 256+4*i) for i in range(32)]
        assert bank[4:6] == [0x202, 0x55667788] and bank[8:10] == [cookie, 0]
        assert bank[29] == operation and bank[3] == {1:0x33, 2:0x285, 3:0x131}[operation], bank
        path = self.root / f'RX_BANK_{cookie}.bin'
        atomic_bytes(path, b''.join(word.to_bytes(4, 'little') for word in bank))
        self.rx_banks.append(dict(cookie=cookie, operation=operation, words=bank, bank=descriptor(path)))
        if before_release:
            before_release(bank)
        for offset, value in [(16, cookie), (20, 0), (40, 5)]:
            self.control(2, 2, offset, value)

    def configure_tx(self, cfg):
        # Preserve the existing loadSSB ticket2/ACK16/loader path before this.
        assert len(self.rpc_jobs) == 1
        self.control(2, 1, 0, 176 | (144 << 9) | (14 << 18), 0)
        self.control(2, 1, 4, 153 | (1894 << 12), 0)
        self.control(2, 1, 8, 1, 0)
        assert self.bridge.access(13)[1] == 0
        self.receiver_command(1, 1)
        self.receiver_command(2, 2, 1)
        self.control(1, 2, 4, expected=0x10000)
        super().configure_tx(cfg)
        # Only the actual first TX start event may launch RX arithmetic input.
        assert self.bridge.access(133)[1] == 0

    def after_grid(self, slot):
        # No new RPC delays between the two TX admissions or before END.
        super().after_grid(slot)
        if slot == 1:
            assert self.bridge.access(134)[1] == 0
            self.control(1, 3, 0, expected=0x49535152)
            self.control(1, 1, 12, expected=31)
            self.receiver_command(3, 3,
                before_release=lambda bank:self.control(1, 2, 256+22*4, expected=12))
            assert self.rx_banks[-1]['words'][22:24] == [12, 0]

    def run_tail(self, case):
        result = super().run_tail(case)
        assert len(self.rpc_jobs) >= 137 and len(self.rx_banks) == 3
        assert sum(row['window'] == 2 for row in self.rpc_jobs) >= 130
        assert diagnostic(self.lib, self.control_source)['retired'] == len(self.rpc_jobs)
        path = self.root / 'COMBINED_C_QA.json'
        atomic_json(path, dict(status='PASS_SAME_HSC_HFS_HMS_SDK_TX_AND_CONTEXT_RX_C_MODEL',
            jobs=self.rpc_jobs, rx_banks=self.rx_banks, ascii_replies=self.ascii_replies,
            source_rows=self.bridge.rows, source_final=diagnostic(self.lib, self.control_source),
            rx_register_direct_operations=0, all_rx_register_controls_fresh_ethernet=True,
            same_hsc_hfs_hms_owner=True, hds_parallel_owner_used=False,
            retained_original_tx_handlers_used=True, fake_dma_cache_and_ioc=True,
            physical_adc_tick_or_applied_epochs_qualified=False,
            physical_rf_stop_or_25ms_qualified=False, indefinite_streaming_qualified=False,
            hardware_accessed=False, rf_operations=0))
        return dict(result, combined=descriptor(path))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(), actor_type=CombinedActor,
        bridge_type=CombinedBridge, config_name='TX72_LBM_INPUT.json')
