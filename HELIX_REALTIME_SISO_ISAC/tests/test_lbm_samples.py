"""Signed lane/control oracle from the pinned LBM source contract."""
import struct,unittest
from helix_isac.transport.lbm_samples import profile,from_control,pairs,vector_storage

class LbmSampleContractTests(unittest.TestCase):
 def test_reference_canonical_control(self):self.assertEqual(profile(4032).control,0x6007e)
 def test_partial_control_uses_storage_and_logical_count_separately(self):
  p=profile(4032,1004);self.assertEqual((p.samples,p.control),(1004,0x2007e));self.assertEqual(len(pairs(bytes(4032),p)),502)
 def test_short_raw_tail_is_not_iq_padding(self):
  for n in [0,16,16400,262160]:
   with self.subTest(n=n):
    with self.assertRaises(ValueError):profile(n)
 def test_control_rejects_reserved_odd_zero_and_mismatched_groups(self):
  for word in [0,0x10001,0x80001,0x60002,-1]:
   with self.subTest(word=word):
    with self.assertRaises(ValueError):from_control(32,word)
 def test_four_legal_remainders_round_trip(self):
  for n in [2,4,6,8,10,12,14,16,65536]:
   p=profile(len(vector_storage(n)),n);self.assertEqual(from_control(p.storage_bytes,p.control),p)
 def test_signed_lane_and_output_byte_order(self):
  raw=struct.pack('<16h',*range(-8,8));out=pairs(raw,profile(32));self.assertEqual(struct.unpack('<4h',out[0]),(-1,-2,7,6));self.assertEqual(struct.unpack('<4h',out[-1]),(-7,-8,1,0))
 def test_nonuniform_signed_vectors_have_independent_quadratures(self):
  p=profile(64,12);out=pairs(vector_storage(12),p);i0,i1,q0,q1=struct.unpack('<4h',out[0]);self.assertEqual((i0,i1),(0x1100,0x1125));self.assertEqual((q0,q1),(0x9900-65536,0x9925-65536));self.assertEqual(len(out),6)
 def test_logical_samples_must_end_in_last_storage_vector(self):
  for samples in [0,1,3,8,18,True]:
   with self.subTest(samples=samples):
    with self.assertRaises(ValueError):profile(64,samples)
 def test_wrong_data_length_does_not_convert(self):
  with self.assertRaises(ValueError):pairs(bytes(16),profile(32))
