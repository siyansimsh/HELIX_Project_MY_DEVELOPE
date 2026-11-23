"""Original MAC fault -> PFS -> actual HSC/HFS -> single SDK DMA model stop."""
import ctypes as C
from pathlib import Path
import sys

from helix_isac.storage import atomic_bytes, atomic_json, checked, descriptor, load
from helix_isac.transport.control_rx_ingress import frame, xgmii
from dma0_rtl_checks import SdkActor, SdkBridge, main
import register_rpc_checks as rpc


class ContextPlatformBridge(SdkBridge):
    injected = False

    def access(self, kind, offset=0, value=0):
        if kind == 131:
            self.injected = True
        before = None if self.fixture is None else int(self.lib.hjd_info(self.fixture, 19))
        result = super().access(kind, offset, value)
        row = self.rows[-1]
        row['sdk_device_events_before_access'] = before
        status = row['model_status']
        assert status['unknown_fault_state'] == 0, status
        if not self.injected:
            assert all(status[key] == '00000000' for key in [
                'session_faults_hex', 'context_faults_hex', 'mac_rx_status_faults_hex']), status
        return result


class ContextPlatformActor(SdkActor):
    def run_tail(self, case):
        assert case == 0
        # Prefix() already completed and retired one actual HRC/HRE/HRT through
        # original MAC, retained C dispatcher, actual AXI model and MAC TERM.
        assert self.info(4, 7, 8, 9) == [1, 2, 1, 1]
        assert self.arm() == 0 and self.info(0, 2) == [2, 2]
        request = rpc.request(instance=100, session=202, transaction=2,
            op=1, window=1, offset=20, value=0, strobe=0)
        wire = frame(request, kind='BAD_FCS', identification=53000)
        words = xgmii(wire)
        request_path = self.root / 'fresh/OUTER_FAULT_HRC.bin'
        wire_path = self.root / 'fresh/OUTER_FAULT_ETHERNET.bin'
        atomic_bytes(request_path, request)
        atomic_bytes(wire_path, wire)
        atomic_bytes(self.bridge.work / 'OUTER_BAD_FCS_INPUT.hex',
            ''.join(f'{ctrl:02x}{data:016x}\n' for data, ctrl in words).encode())
        assert self.bridge.access(131, 0, len(words))[1] == 0
        first = len(self.bridge.rows)
        assert self.step() < 0
        failed_step_rows = self.bridge.rows[first:]
        assert failed_step_rows and all(row['kind'] == 44 for row in failed_step_rows)
        irq_row = failed_step_rows[0]
        assert irq_row['offset'] == 8 and irq_row['data'] & 2
        assert irq_row['sdk_owners_before_access'][:3] == [2, 1, 2]
        # The real HFS interposer must stop both SDK channels before the next
        # PFS nonce/bank callback, while the receive has no IOC or HRE packet.
        after_irq = failed_step_rows[1]
        assert after_irq['sdk_owners_before_access'][:3] == [5, 6, 4]
        events = [[int(self.lib.hjd_event(self.bridge.fixture, i, j)) for j in range(4)]
            for i in range(int(self.lib.hjd_info(self.bridge.fixture, 19)))]
        stops = [i for i, event in enumerate(events) if event[0] == 2
            and event[1] in (0, 0x30) and event[3] in (0x10000, 0x20000)]
        assert len(stops) == 2
        assert all(irq_row['sdk_device_events_before_access'] <= i
            < after_irq['sdk_device_events_before_access'] for i in stops)
        codes = []
        for _ in range(8):
            code = self.lib.hsc_poll_stop(self.controller, self.deadline())
            codes.append(code)
            assert code >= 0
            scheduler, guard, dma = self.all_diagnostics()
            if guard['bank_valid'] and dma['phase'] == 3:
                break
        assert scheduler['stopped'] == scheduler['stop_requests'] == 1
        assert scheduler['errors'] == guard['monitor_fault'] == guard['local_faults'] == 0
        assert guard['stopped'] == guard['bank_valid'] == 1
        assert guard['bank'][13] & (1 << 6)
        assert dma['phase'] == 3 and dma['isolated'] == dma['stop_calls'] == 1
        assert dma['stop_written'] == 3 and dma['stable_halts'] >= 2
        assert self.lib.hjd_get_reg(self.bridge.fixture, 4) & 1
        assert self.lib.hjd_get_reg(self.bridge.fixture, 0x34) & 1
        assert self.info(0, 1, 2, 4) == [5, 6, 4, 1]
        event_count = int(self.lib.hjd_info(self.bridge.fixture, 19))
        assert self.arm() < 0 and self.step() < 0
        assert int(self.lib.hjd_info(self.bridge.fixture, 19)) == event_count
        assert self.loaded is None and C.string_at(self.buffer, len(self.data)) == b'\xa5' * len(self.data)
        assert self.bridge.access(132)[1] == 0
        record = dict(status='PASS_CONTEXT_OUTER_ORIGINAL_MAC_PFS_NATIVE_SUPERVISOR_SINGLE_SDK_STOP',
            fault_request=descriptor(request_path), fault_wire=descriptor(wire_path),
            scheduler=scheduler, guard=guard, dma=dma,
            failed_step_rows=failed_step_rows, stop_event_ordinals=stops,
            stop_poll_codes=codes, all_device_events=events,
            stop_before_next_nonce_or_bank_callback=True, receive_ioc_or_new_hre_required=False,
            exact_native_prefix_completed=1, owned_rx_not_rearmed=True,
            buffer_reclaimed=False, fft_input_words=0, context_windows=0,
            active_fft_fault_or_full_tx_sdk_flow_qualified=False,
            physical_rf_stop_or_25ms_qualified=False, hardware_accessed=False, rf_operations=0)
        atomic_json(self.root / 'CONTEXT_PLATFORM_C_QA.json', record)
        return record


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(), actor_type=ContextPlatformActor,
        bridge_type=ContextPlatformBridge, config_name='DMA0_RTL_INPUT.json')
