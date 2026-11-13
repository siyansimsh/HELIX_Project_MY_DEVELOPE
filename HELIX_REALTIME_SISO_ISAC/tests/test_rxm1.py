"""RXM1 synthetic wire contract tests. No RF time or producer qualification."""
from dataclasses import replace
import hashlib
import struct
import unittest
from helix_isac.transport.rxm1 import (Assembler,Context,Packet,RxmError,GRID_BYTES,
    PAYLOAD_BYTES,PACKETS,HEADER,MAX64,packetize,legacy_shape_assessment)

RAW=bytes((i*31+i//256)%256 for i in range(GRID_BYTES))
LONG_STREAM_REPORT={}


def wires(seq=1,raw=RAW,**kw):return packetize(raw,Context(0x123456789abcdef0,2,seq,**kw))
def owner(**kw):return Assembler(0x123456789abcdef0,2,first_sequence=kw.pop('first_sequence',1),**kw)


class RxmWireTests(unittest.TestCase):
    def test_fixed_header_offsets_and_little_endian_literal(self):
        w=wires(0x100000001)[0]
        self.assertEqual(w[:16],bytes.fromhex('48525831010080000000000001000000'))
        self.assertEqual(w[16:40],bytes.fromhex('f0debc9a7856341202000000000000000100000001000000'))
        self.assertEqual(struct.unpack_from('<II4H',w,96),(97440,0,8192,0,12,1))
        self.assertEqual(w[120:128],bytes(8));self.assertEqual(HEADER.size,128)

    def test_full_and_tail_fragment_geometry_and_exact_grid_roundtrip(self):
        packets=[Packet.decode(w) for w in wires()]
        self.assertEqual([len(p.payload) for p in packets],[8192]*11+[7328])
        self.assertEqual(b''.join(p.payload for p in packets),RAW)
        self.assertEqual([p.index for p in packets],list(range(12)))
        self.assertEqual([p.encode() for p in packets],wires())

    def test_malformed_schema_geometry_and_lengths_are_rejected(self):
        source=wires()[0]
        for offset,fmt,value in [(0,'I',0),(4,'H',2),(6,'H',120),(8,'I',32),(12,'I',2),
            (16,'Q',0),(24,'Q',0),(32,'Q',0),(96,'I',97432),(100,'I',8),
            (104,'H',8184),(106,'H',12),(108,'H',13),(110,'H',2),(120,'Q',1)]:
            with self.subTest(offset=offset):
                changed=bytearray(source);struct.pack_into('<'+fmt,changed,offset,value)
                with self.assertRaises(RxmError):Packet.decode(bytes(changed))
        for bad in [source[:-1],source+b'x',source[:127],bytes(97440),bytearray(source)]:
            with self.assertRaises(RxmError):Packet.decode(bad)

    def test_absent_ticks_and_phase_stay_unknown(self):
        c=Packet.decode(wires()[0]).context;h=c.timing_assertions()
        for field in ['rf_ticks','tick_hz_num','tick_hz_den','clock_epoch','sync_epoch','cfo_epoch','cpe_epoch','nco_epoch']:
            self.assertIsNone(h[field])
        self.assertFalse(h['physical_time_qualified']);self.assertFalse(h['phase_coherence_qualified'])
        self.assertEqual(h['tx_association'],'UNKNOWN')

    def test_producer_tick_phase_assertions_do_not_grant_qualification(self):
        p=Packet.decode(wires(flags=31,tick=0,clock_epoch=3,tick_hz_num=61440000,tick_hz_den=1,
            tick_domain=1,sync_epoch=5,cfo_epoch=6,cpe_epoch=7,nco_epoch=8)[0])
        h=p.context.timing_assertions();self.assertEqual(h['rf_ticks'],0)
        self.assertEqual([h[x] for x in ['sync_epoch','cfo_epoch','cpe_epoch','nco_epoch']],[5,6,7,8])
        self.assertFalse(h['physical_time_qualified']);self.assertFalse(h['phase_coherence_qualified'])

    def test_validity_bits_require_matching_nonzero_epoch_or_tick_domain(self):
        for kw in [dict(tick=1),dict(clock_epoch=1),dict(flags=1),dict(flags=2),dict(sync_epoch=1),
            dict(flags=1,clock_epoch=1,tick_hz_num=10,tick_hz_den=1,tick_domain=2),dict(flags=32),dict(nonce=True)]:
            with self.subTest(kw=kw):
                c=replace(Context(1,1,1),**kw)
                with self.assertRaises(RxmError):c.validate()

    def test_raw_shape_and_fragment_index_are_strict(self):
        for raw in [RAW[:-8],RAW+b'12345678',bytearray(RAW)]:
            with self.assertRaises(RxmError):packetize(raw,Context(1,1,1))
        for index in [True,-1,12,65536]:
            with self.assertRaises(RxmError):Packet(Context(1,1,1),index,bytes(8192)).encode()

    def test_legacy_shape_cannot_detect_equal_length_swap_or_duplicate(self):
        chunks=[RAW[i*8192:(i+1)*8192] for i in range(12)]
        # This deterministic pattern repeats, so force independent packet values.
        chunks[0]=bytes(8192);chunks[1]=bytes([1])*8192
        reordered=[chunks[1],chunks[0],*chunks[2:]]
        duplicate=[chunks[0],chunks[0],*chunks[2:]]
        self.assertNotEqual(b''.join(chunks),b''.join(reordered));self.assertNotEqual(b''.join(chunks),b''.join(duplicate))
        for variant in [chunks,reordered,duplicate]:
            r=legacy_shape_assessment(map(len,variant));self.assertTrue(r['shape_complete'])
            self.assertEqual(r['wire_packet_order'],'UNKNOWN');self.assertIsNone(r['packet_loss'])


class RxmAssemblerTests(unittest.TestCase):
    def test_packet_reorder_is_reconstructed_by_wire_index(self):
        a=owner();events=[]
        for i,w in enumerate(reversed(wires())):events+=a.feed(w,i)
        self.assertEqual(len(events),1);e=events[0];self.assertEqual(e.status,'COMPLETE')
        self.assertEqual(e.raw,RAW);self.assertEqual(e.raw_sha256,hashlib.sha256(RAW).hexdigest())
        self.assertEqual(e.received_mask,4095);self.assertEqual(a.retained_bytes,0)

    def test_grid_reorder_waits_for_prior_identity_and_emits_in_order(self):
        a=owner();out=[]
        for seq in [4,2,3,1]:
            for w in reversed(wires(seq)):out+=a.feed(w,0)
        self.assertEqual([x.sequence for x in out],[1,2,3,4]);self.assertTrue(all(x.raw==RAW for x in out))
        self.assertEqual(a.peak_retained_bytes,4*GRID_BYTES);self.assertEqual(a.snapshot(),())

    def test_same_duplicate_does_not_complete_a_missing_packet(self):
        a=owner();w=wires();self.assertEqual(a.feed(w[0],0),[])
        duplicate=a.feed(w[0],1);self.assertEqual(duplicate[0].status,'DUPLICATE')
        for part in w[2:]:self.assertEqual(a.feed(part,2),[])
        gap=a.expire(100000)[0];self.assertEqual(gap.status,'PARTIAL_GRID_GAP');self.assertEqual(gap.missing_packets,(1,))
        self.assertIsNone(gap.raw);self.assertEqual(len(gap.partial_packets),11)
        self.assertEqual(a.counts['complete_grids'],0);self.assertEqual(a.counts['duplicates'],1)

    def test_conflicting_duplicate_retains_first_bytes_and_poison(self):
        a=owner();w=wires()[0];a.feed(w,0);before=a.snapshot();changed=w[:-1]+bytes([w[-1]^1])
        with self.assertRaisesRegex(RxmError,'CONFLICTING_DUPLICATE'):a.feed(changed,1)
        self.assertEqual(a.snapshot(),before)
        with self.assertRaisesRegex(RxmError,'CONFLICTING_DUPLICATE'):a.feed(w,2)

    def test_changed_grid_context_is_not_joined(self):
        a=owner();a.feed(wires()[0],0)
        with self.assertRaisesRegex(RxmError,'GRID_CONTEXT_CHANGED'):a.feed(wires(flags=2,sync_epoch=1)[1],1)
        self.assertEqual(a.snapshot()[0]['received_mask'],1)

    def test_epoch_or_instance_change_keeps_old_partial(self):
        for field in ['epoch','nonce']:
            a=owner();a.feed(wires()[0],0);p=Packet.decode(wires()[1]);bad=replace(p,context=replace(p.context,**{field:9})).encode()
            with self.assertRaisesRegex(RxmError,'RX_INSTANCE_OR_EPOCH_CHANGED'):a.feed(bad,1)
            self.assertEqual(a.snapshot()[0]['received_mask'],1)

    def test_faulted_matching_producer_stops_without_completion(self):
        a=owner();a.feed(wires()[0],0)
        with self.assertRaisesRegex(RxmError,'RX_OBSERVATION_FAULT'):a.feed(wires(faults=1)[1],1)
        self.assertEqual(a.counts['complete_grids'],0);self.assertEqual(a.retained_bytes,8192)

    def test_missing_whole_grid_is_not_counted_as_twelve_lost_datagrams(self):
        a=owner();out=[]
        for w in wires(2):out+=a.feed(w,0)
        self.assertEqual(out,[]);out=a.expire(100000)
        self.assertEqual([x.status for x in out],['GRID_NOT_OBSERVED','COMPLETE'])
        self.assertEqual(out[0].missing_packets,());self.assertIsNone(out[0].context)
        self.assertEqual(a.counts['unobserved_grids'],1)

    def test_duplicate_never_renews_assembly_deadline(self):
        a=owner();w=wires()[0];a.feed(w,0);a.feed(w,99999)
        out=a.expire(100000);self.assertEqual(len(out),1);self.assertEqual(out[0].reason,'HOST_ASSEMBLY_DEADLINE')

    def test_driver_expire_before_feed_preserves_gap_then_marks_late_stale(self):
        a=owner();w=wires()[0];a.feed(w,0);gap=a.expire(100000)
        self.assertEqual(gap[0].received_mask,1);stale=a.feed(w,100000)
        self.assertEqual(stale[0].status,'STALE_UNVERIFIED');self.assertIsNone(stale[0].raw)
        self.assertEqual(a.counts['stale_unverified'],1)

    def test_missing_expire_call_fails_without_losing_partial_evidence(self):
        a=owner();a.feed(wires()[0],0)
        with self.assertRaisesRegex(RxmError,'EXPIRE_REQUIRED_BEFORE_FEED'):a.feed(wires()[1],100000)
        self.assertEqual(a.snapshot()[0]['received_mask'],1)

    def test_window_overrun_never_evicts_or_allocates_more_grids(self):
        a=owner();a.feed(wires(4)[0],0);before=a.snapshot()
        with self.assertRaisesRegex(RxmError,'REORDER_WINDOW_EXCEEDED'):a.feed(wires(5)[0],1)
        self.assertEqual(a.snapshot(),before);self.assertEqual(len(before),4)

    def test_invalid_datagram_retains_existing_buffers_and_first_error(self):
        a=owner();a.feed(wires()[0],0)
        with self.assertRaisesRegex(RxmError,'DATAGRAM_LENGTH'):a.feed(b'x',1)
        with self.assertRaisesRegex(RxmError,'DATAGRAM_LENGTH'):a.expire(0)
        self.assertEqual(a.snapshot()[0]['received_mask'],1)

    def test_host_clock_regression_is_not_an_rf_epoch(self):
        a=owner();a.feed(wires()[0],10)
        with self.assertRaisesRegex(RxmError,'HOST_CLOCK_REGRESSED'):a.expire(9)
        self.assertEqual(a.epoch,2)

    def test_close_flushes_only_observed_window_and_never_invents_future_grids(self):
        a=owner();self.assertEqual(a.close(0),[])
        b=owner();b.feed(wires(2)[0],0);out=b.close(1)
        self.assertEqual([(x.sequence,x.status) for x in out],[(1,'GRID_NOT_OBSERVED'),(2,'PARTIAL_GRID_GAP')])
        self.assertEqual(b.retained_bytes,0)
        with self.assertRaisesRegex(RxmError,'ASSEMBLER_CLOSED'):b.feed(wires(3)[0],2)

    def test_sequence_64bit_boundary_and_exhaustion_never_wraps(self):
        for start in [0xFFFFFFFF,MAX64]:
            a=owner(first_sequence=start);out=[]
            for w in wires(start):out+=a.feed(w,0)
            self.assertEqual(out[0].sequence,start);self.assertEqual(a.base,start+1)
            if start==MAX64:
                with self.assertRaisesRegex(RxmError,'SEQUENCE_EXHAUSTED'):a.feed(wires(1)[0],1)
            else:
                out=[]
                for w in wires(start+1):out+=a.feed(w,1)
                self.assertEqual(out[0].sequence,0x100000000)

    def test_bad_resource_bounds_and_types_are_rejected(self):
        for kw in [dict(window=0),dict(window=5),dict(timeout_us=0),dict(timeout_us=1000001),dict(first_sequence=True)]:
            with self.assertRaises(RxmError):owner(**kw)
        a=owner()
        with self.assertRaises(RxmError):a.expire(True)

    def test_constructed_counter_exhaustion_does_not_retire_half_an_output_batch(self):
        a=owner()
        for w in wires(2):a.feed(w,0)
        first=wires(1)
        for w in first[:-1]:a.feed(w,0)
        a.counts['complete_grids']=MAX64-1 # Explicit model seed, not actual lifetime traffic.
        with self.assertRaisesRegex(RxmError,'COUNTER_EXHAUSTED'):a.feed(first[-1],0)
        self.assertEqual(a.base,1);self.assertEqual(a.counts['complete_grids'],MAX64-1)
        self.assertEqual([s['received_mask'] for s in a.snapshot()],[4095,4095])

    def test_thousand_synthetic_grids_keep_four_grid_memory_bound(self):
        a=owner();completed=0
        for block in range(0,1000,4):
            out=[]
            for seq in range(block+4,block,-1):
                raw=seq.to_bytes(8,'little')+RAW[8:]
                for w in reversed(wires(seq,raw=raw)):out+=a.feed(w,block)
            self.assertEqual([e.sequence for e in out],list(range(block+1,block+5)))
            for e in out:self.assertEqual(e.raw,e.sequence.to_bytes(8,'little')+RAW[8:])
            completed+=len(out);self.assertEqual(a.retained_bytes,0)
        self.assertEqual(completed,1000);self.assertEqual(a.counts['datagrams'],12000)
        self.assertEqual(a.peak_retained_bytes,389760);self.assertEqual(a.close(1001),[])
        LONG_STREAM_REPORT.update(source_kind='SYNTHETIC_RXM1_BYTES',complete_grids=completed,
            datagrams=a.counts['datagrams'],peak_retained_payload_bytes=a.peak_retained_bytes,
            retained_after=a.retained_bytes,window=4,hardware_accessed=False,rf_operations=0)
