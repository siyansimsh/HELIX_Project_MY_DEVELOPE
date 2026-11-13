"""Actual saved RTL envelopes through compiled dispatcher/service, not a board."""
import ctypes as C
from pathlib import Path
import struct
import sys

from helix_isac.storage import descriptor, atomic_json
import register_rpc_checks as rpc


class Reply(C.Structure):
    _fields_ = [('payload', C.c_ubyte * 64), ('capture_sequence', C.c_uint64),
                ('peer_ip', C.c_uint32), ('peer_port', C.c_uint16), ('local_port', C.c_uint16)]


def main(library, root):
    lib = C.CDLL(str(library))
    rpc.LIB = lib
    lib.hrc_service_size.restype = C.c_size_t
    lib.hrc_init.argtypes = [C.c_void_p, C.c_size_t, C.c_uint64, C.c_uint64, rpc.NOW, rpc.IO, C.c_void_p]
    lib.hrc_handle.argtypes = [C.c_void_p, C.c_void_p, C.c_size_t, C.c_void_p, C.c_size_t]
    lib.hrd_size.restype = C.c_size_t
    lib.hrd_init.argtypes = [C.c_void_p, C.c_size_t, C.c_void_p, C.c_uint64, C.c_uint32, C.c_uint16, C.c_uint16]
    lib.hrd_handle.argtypes = [C.c_void_p, C.c_void_p, C.c_size_t, C.POINTER(Reply)]
    lib.hrd_send_failed.argtypes = [C.c_void_p]
    cases, products, rtl = [], [], []
    class Dispatcher:
        def __init__(self, seed=1, backend=None):
            self.values = {}
            def bus(op, window, offset, value, strobe, deadline):
                if backend:
                    return backend(op, window, offset, value, strobe, deadline)
                if op == 2:
                    self.values[(window, offset)] = value
                return self.values.get((window, offset), 0), 0
            self.service = rpc.Service(bus)
            self.state = C.create_string_buffer(lib.hrd_size())
            assert lib.hrd_init(self.state, len(self.state), self.service.state, seed, 0xc0000201, 42000, 10000) == 0

        def call(self, wire):
            reply = Reply()
            code = lib.hrd_handle(self.state, wire, len(wire), C.byref(reply))
            return code, reply

    streams = []
    for mode, seed, count in [(0, 1, 2), (1, 0xfffffffe, 3), (2, 0xffffffffffffffff, 1)]:
        path = root/'work'/f'ENVELOPE_{mode}.hex'
        words = [int(line, 16) for line in path.read_text().splitlines()]
        assert len(words) == 12 * count
        frames = [b''.join(struct.pack('<Q', word) for word in words[n:n+12]) for n in range(0, len(words), 12)]
        for index, wire in enumerate(frames):
            header = struct.pack('<4sHHQIHHII', b'HRE1', 1, 1, seed+index, 0xc0000201, 42000, 10000, 64, 0)
            payload = rpc.request(transaction=index+1, op=2 if index == 0 else 1,
                                  value=42 if index == 0 else 0, strobe=15 if index == 0 else 0)
            assert wire == header+payload
            frame_path = root/'observed'/f'ENVELOPE_{mode}_{index}.bin'
            frame_path.parent.mkdir(exist_ok=True)
            frame_path.write_bytes(wire)
            products.append(descriptor(frame_path))
        rtl.append(dict(mode=mode, seed=seed, frames=count, source=descriptor(path)))
        streams.append(frames)
        dispatcher = Dispatcher(seed)
        replies = []
        for index, wire in enumerate(frames):
            code, reply = dispatcher.call(wire)
            assert code == 64 and (reply.peer_ip, reply.peer_port, reply.local_port) == (0xc0000201, 42000, 10000)
            assert reply.capture_sequence == seed+index
            fields = rpc.WIRE.unpack(bytes(reply.payload))
            assert fields[:2] == (b'HRA1', 1) and fields[3:6] == (101, 202, index+1)
            assert fields[8:] == ((0 if index == 0 else 42), 0, 0, 3, 0, 0)
            replies.append(dict(capture_sequence=reply.capture_sequence, peer_ip=reply.peer_ip,
                peer_port=reply.peer_port, local_port=reply.local_port, payload_hex=bytes(reply.payload).hex()))
        assert len(dispatcher.service.calls) == count
        cases.append(dict(name=f'actual_rtl_stream_{mode}', backend_calls=dispatcher.service.calls, replies=replies))
    valid = streams[0][0]
    def reject(name, wire, expected):
        dispatcher = Dispatcher()
        code, reply = dispatcher.call(wire)
        assert code == expected and not dispatcher.service.calls, (name, code)
        assert dispatcher.call(valid)[0] == -7 and not dispatcher.service.calls
        cases.append(dict(name=name, error=code, backend_calls=0, subsequent_error=-7))
    for size in [64, 95, 97]:
        reject(f'actual_length_{size}', (valid+b'\x00')[:size], -2)
    for name, offset, data in [('magic',0,b'BAD1'),('version',4,b'\x02'),('flags',6,b'\x00'),
                               ('payload_length',24,struct.pack('<I',63)),('reserved',28,b'\x01')]:
        wire = bytearray(valid);wire[offset:offset+len(data)] = data
        reject(name, bytes(wire), -3)
    for name, offset, data in [('peer_ip',16,struct.pack('<I',0xc0000202)),
                               ('peer_port',20,struct.pack('<H',42001)),('local_port',22,struct.pack('<H',10001))]:
        wire = bytearray(valid);wire[offset:offset+len(data)] = data
        reject(name, bytes(wire), -4)
    for sequence in [0, 2, 1 << 32]:
        wire = bytearray(valid);wire[8:16] = struct.pack('<Q',sequence)
        reject(f'bad_sequence_{sequence}', bytes(wire), -5)
    wire = bytearray(valid);wire[32:36] = b'BAD1'
    reject('invalid_hrc_payload', bytes(wire), -6)
    dispatcher = Dispatcher()
    assert dispatcher.call(valid)[0] == 64
    assert dispatcher.call(valid)[0] == -5
    assert dispatcher.call(streams[0][1])[0] == -7
    assert len(dispatcher.service.calls) == 1
    cases.append(dict(name='duplicate_dma_envelope_never_reexecutes', backend_calls=1, error=-5))
    dispatcher = Dispatcher()
    assert dispatcher.call(valid)[0] == 64
    lib.hrd_send_failed(dispatcher.state)
    assert dispatcher.call(streams[0][1])[0] == -7 and len(dispatcher.service.calls) == 1
    cases.append(dict(name='failed_explicit_peer_send_poison', backend_calls=1, subsequent_error=-7))
    def failure(*args):
        raise OSError('bounded bus did not return a response')
    dispatcher = Dispatcher(backend=failure)
    code, reply = dispatcher.call(valid)
    assert code == 64 and rpc.WIRE.unpack(bytes(reply.payload))[10:12] == (6,1)
    assert dispatcher.call(streams[0][1])[0] == -7 and len(dispatcher.service.calls) == 1
    cases.append(dict(name='backend_failure_reply_has_explicit_peer_and_no_retry', backend_calls=1,
                      peer_ip=reply.peer_ip, peer_port=reply.peer_port, payload_hex=bytes(reply.payload).hex()))
    dispatcher = Dispatcher(0xffffffffffffffff)
    assert dispatcher.call(streams[2][0])[0] == 64 and dispatcher.call(streams[2][0])[0] == -7
    assert len(dispatcher.service.calls) == 1
    cases.append(dict(name='max64_exhaustion_without_wrap', backend_calls=1, subsequent_error=-7))
    result = dict(schema='HELIX_CONTROL_ENVELOPE_QA_V1', status='PASS_RTL_ENVELOPES_AND_C_DISPATCH_CALLBACK_MODEL',
        rtl=rtl, emitted_envelopes=6, emitted_bytes=576, products=products, cases=cases, c_cases=len(cases),
        payload_or_peer_filled_from_reference=False, register_backend='EXPLICIT_CALLBACK_MODEL',
        legacy_ascii_preservation_integrated=False, dma_driver_integrated=False, firmware_integrated=False,
        physical_peer_or_25ms_qualified=False, hardware_accessed=False, rf_operations=0,
        new_crc_evaluations=0, old_hrc24_checks_rerun=False, new_fft_or_mac_simulations=0)
    atomic_json(root/'CONTROL_ENVELOPE_QA.json',result)
    print(result['status'],len(cases),'C cases,6 RTL envelopes/576 bytes')


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
