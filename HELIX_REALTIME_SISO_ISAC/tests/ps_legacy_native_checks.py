"""Extend the unchanged HRC C actor with fresh legacy PS input and C reply."""
import ctypes as C
from pathlib import Path
import sys
from helix_isac.storage import load,checked,descriptor,atomic_json
import ps_data_native_checks as base


class LegacyBridge(base.NativeBridge):
    def access(self,kind,offset=0,value=0):
        result=super().access(kind,offset,value)
        if kind==14:
            binding=load(self.root/'LEGACY_INPUT.json')
            self.access(16)
            for row in binding['frames']:self.access(17,row['index'],row['words'])
            observed=self.work/'LEGACY_PS.hex'
            # The RTL writer is live; operation17 has completed and flushes its
            # accepted-byte record before publishing the operation response.
            words=[tuple(int(v,16) for v in line.split()) for line in observed.read_text().splitlines()]
            payload=b''.join(d.to_bytes(8,'little')[:keep.bit_count()] for d,keep,last in words)
            assert payload.hex()==binding['ps_payload_hex']
            lib=C.CDLL(str(checked(binding['binary'])))
            lib.hcp_run_legacy.argtypes=[C.c_void_p,C.c_size_t];lib.hc_host_reset.restype=None
            lib.hc_host_result.argtypes=[C.POINTER(C.c_uint64),*([C.POINTER(C.c_uint32)]*3)]
            lib.hc_host_reset();assert lib.hcp_run_legacy(payload,len(payload))==0
            address=C.c_uint64();reply=C.c_uint32();reads=C.c_uint32();replies=C.c_uint32()
            assert lib.hc_host_result(C.byref(address),C.byref(reply),C.byref(reads),C.byref(replies))==0
            assert (address.value,reply.value,reads.value,replies.value)==(5,0xcafe0005,1,1)
            self.access(18,0,reply.value);self.access(19)
            atomic_json(self.root/'LEGACY_C_QA.json',dict(status='PASS_FRESH_PS_BYTES_TO_ORIGINAL_C_PARSER',payload_hex=payload.hex(),binary=binding['binary'],
                address=address.value,value=reply.value,reads=reads.value,replies=replies.value,device_access_is_host_stub=True,
                actual_ps_words=descriptor(observed),saved_ps_reply_used=False))
        return result


if __name__=='__main__':
    base.NativeBridge=LegacyBridge
    base.main(Path(sys.argv[1]).resolve())
