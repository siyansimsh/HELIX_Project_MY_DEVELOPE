"""Pinned reference RX72 export, full FFT HDL and explicitly selected FIFO models.
These files are not a deployment manifest. No original source is changed.
"""
from pathlib import Path
import re
from ..storage import REPO,atomic_bytes,atomic_json,descriptor,sha256

ROOT='fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src'
FIFO_MODEL='research/HELIX_RX72_M08M09_DIAGNOSTIC_BUILD_001/validation/ofdm_fifo_models.vhd'
REFERENCE_INPUTS={
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/Complex4Multiply.vhd': '254fc6f6def8e5f080a164d1efa7a5b20b4edb6d019ff1868e4af381fafc5955',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/Complex4Multiply_block.vhd': 'eb2d99c068bde8fd4cb9e75c498b302b40aec0b2867ceafc94a7f88827259ffb',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/Complex4Multiply_block1.vhd': 'fbd0585d5d011a89d8ee480d1518bf375ce22f62348ec31b4d58cade944d14c1',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/Complex4Multiply_block2.vhd': '4be861acf76ae5ef07e582a7588450fa1f8f22c3614a9342c2582792ba6fbb9a',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/Complex4Multiply_block3.vhd': 'd331f943726d76839a44e372c7c13264fb9dcb3e4198cb9d57ffbebc078cca6d',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/Complex4Multiply_block4.vhd': '9179585a07f0a26276aa36b1afbdac43366a7fb34a390e59c77c7807ea9787e6',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/Complex4Multiply_block5.vhd': '38a1cea4e94b64b9a619155b2b0ce01731b6378e8f0cca67357dcf630e2cb860',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/Complex4Multiply_block6.vhd': '251400a945c774326dfd29c4735db69472ba9f03a050aa2a2c9c1431fef05230',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/Complex4Multiply_block7.vhd': 'fc13c3f8ea3138c89134c15693aeb557dc6ce48b273f443d7c16497cb3076a97',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/FFT_HDL_Optimized.vhd': '851cbc8d3d770fc04c613cb6fa9cee2ff2638a41753e5f041e9eaddfd43abe06',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/FFT_HDL_Optimized_Streaming.vhd': '33d808fff2b709de7a738b26cfb373a329a87eb0d7b28923577585326ef63974',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/FFT_HDL_Optimized_Streaming_pkg.vhd': '543264487d14c40e113127b188f21eaa75e22e7649aae3e6b9131929f88dcd6d',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/OFDM_DEMOD_AXI_LITE.vhd': '9b45a11e9aedb1f84e03ba7cabb06a7746ea3c714c59894693a7c334b2b82fb2',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/OFDM_demod_TOP_v3.vhd': '751bb790ddf37e7913152ed893d6fff26e45e59c1c4276f509ae73dba9c47a7e',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/OFDM_demod_TOP_v3_wrp.vhd': '611f226762b81fc13721259f6cfb953536e1e937975aa3d3d15d25bbfeae6dce',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_CTRL1_1.vhd': '92881a0dbc2e0ff86b6d296a39fc71db00392e9d28868c8af0d7d46a82e0a9ea',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_CTRL1_10.vhd': 'e778185fbb3ef479aec0c54e1e6b68b583dcf82ddfbfddb0ac8e35780b7228f3',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_CTRL1_2.vhd': 'de86b4d72e22f25427dc699e4cb8e2ce19b37daf2ed240b293b90ab86b81b9c4',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_CTRL1_3.vhd': 'fe917bb14d5d1008a4ce147d25b9c282f0880c481bac1be03440edbf5eed63b1',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_CTRL1_4.vhd': '6657ee4885b4a6a23ca2f13128aa83995ba1dd156d4486bf4d41b9721cf6d5e0',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_CTRL1_5.vhd': '5f206494c478babb2fdc9e89445e102bf202eb96fbc193097d79642cde203684',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_CTRL1_6.vhd': '7fb893d3bd9361fbb9d3aeb0e55a8dfb61422cdb6fb5aaf40d44abc7e4c760d6',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_CTRL1_7.vhd': '6e890f1696f213df4a55b2dea3f7ad2082fb0a183d4fed3fa8adf2732ec2c5cc',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_CTRL1_8.vhd': 'f643982c16e1ea708d2a095708e5863337a2f1ab82cfb443c7bd2eb85da40559',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_CTRL1_9.vhd': 'cbb9a67ac68f1f8197dccdec0f117ae32ffca6f45bab22b58f865fc898f83b17',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF1_1.vhd': '87a3c4ad9dc537630bcd97a8653ef4ac49b7135570dbc1ac249866b7b2fe723a',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF1_1_block.vhd': '330371bd2be8a296742a41346b55ba15ef3264e19cf4ab876355f422c325d1ae',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF1_3.vhd': '6dbd185dde7d8c202f81d77a0068b7b41e354f64a84c2dd3bd36f4885137c110',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF1_3_block.vhd': 'be3ac2ccf34520aab2cd6c5b530fa69939284ddce8e80ad523c0280d7695bbee',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF1_5.vhd': '40921c7c579c495e66599973e62988b83cd31c8aeb5fe73a542405bf8eb54507',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF1_5_block.vhd': 'd1db84f627a3b692015698ff3b1df3574012bac8080593d4873ce82384a16ef4',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF1_7.vhd': 'e9fc4b66ef7ff98fd23f0eb8358c85307b26599a29cafad5419e4f9801e0894c',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF1_7_block.vhd': '9a2e79b67f709dff16ed82d102ea302ad299a64fa9e0de24c90e9ffbb3ad0202',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF1_9.vhd': '2e14611777172cdeb9bde0ab41c03a2b770425d3ee6bcccd977a5e7383f90d52',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF1_9_block.vhd': 'e5d9b10f6283965c24b83180c0a4b4435135931df84f10b03d0bd8d23f11a6e0',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF2_10.vhd': '569051008041498389f119ed971f66f9a4ebc8c16f6208c2a9e607d9c560bc11',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF2_10_block.vhd': 'f10be4329d239a48da54ff7b649a55a1d9451f95b0e8b63dc0bf7511be5e3322',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF2_2.vhd': '7f0d39e0161235f270f89f3060bc95c56ba2f25e987f00d2fcbc187e74358e4e',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF2_2_block.vhd': 'c521a813e403bb40ef23f9bb4af087ba8c01a65a5e000d463bae79f8bef58bd6',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF2_4.vhd': 'dbd5be66b76be692dee87f0ae0a4f70ddb795360781763f8aeaebbb3ea9feb69',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF2_4_block.vhd': '75686c40b08c744f70eee3a7168ad6e58e0c15040bcbc338613a3b0b0cb5d02d',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF2_6.vhd': 'd3b0e30de1a0104dc7c04e450294e8115f83496af9cd9bb05d5838b2a2a58054',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF2_6_block.vhd': '1d1aaec1342056fdb6a720d38814ebfbe09669ed5e8cbf23dda269b6ef6dd43a',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF2_8.vhd': '42252a644f3c66e02a09b1d140105854fb2af160e3dd73e4893d72fe1d17d5fa',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDF2_8_block.vhd': '3c34b52de26fe593befc922d18b60088779b163a99107444a9d95425d05ca153',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_SDNF1_11.vhd': '7abb1352386441b4996577b39f5f92d4c612a115883a41f7e819c260dd6c861a',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_bitNaturalMux_1.vhd': '3bf4e4d00207090b95522fadfb01fe6f528f392015c2b3da5d5fc885243ea67f',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_bitNaturalMux_2.vhd': 'b7a0944912d02069d46b8eaf95a591872429844c360494aaec2f4ff869eb43d8',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_bitNatural_1.vhd': '9d06c54307e4f4caa520d0409d4ddf403407d0863793ce8815936ae97b57992c',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/RADIX22FFT_bitNatural_2.vhd': '5affffd948072c2e6a485acb147b03a78bd1aac104a1e0f887bc4f41f7a4705e',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator1.vhd': '8c982ec29591fd8763bd5e171d6a7dcfcdb284b685658f2136faa87254cdcab9',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator10.vhd': '67c1e713fe996cbc98a91b4b5a8623f8b3fcab554f5112e6b2ab707b3ba4efcd',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator10_block.vhd': '68b6717c1d86c7dc21714993ef12b56605566e0756c8bad30e318ce1374523c3',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator1_block.vhd': '58933487eed9cd0a39ce53334ee0bf129463fe580db257ab4403a163786c562b',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator2.vhd': 'fc9c696ee58683f0137fe13d9e2b70d802dbf50d8d34532e49410c81b1afebda',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator2_block.vhd': '36cac9fc6f572946693cfc4f4e5a11db677c22bdca1a946066bdd4770ae8382f',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator3.vhd': '53055fa05e80bc1f332129588b0393b121f0fa4208c924851888ee3f19de23d8',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator3_block.vhd': '370914e56863fbb5f2b366c04e299ccc1e0efa42fb4c3e892b3a0e9a655df822',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator4.vhd': '234b7f9098ec44741c24da1177cc4a37a5a0a79527b32a4d87539beb5a093492',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator4_block.vhd': '146191798307417fef8705ced8e69c2a2acb3c40ea13e753cac3e35bcb577103',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator5.vhd': '6fa99d3d2c6a7e7266def96f16f619619184e95f746517e088fa07e0039f7375',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator5_block.vhd': '1a5eab0d0013f525c240f5ea9ebf524bb54c6eec3342b55fd474353ffe6536af',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator6.vhd': 'f971c3e6516e13d85ba6d6bce5e5038380cac6f782a28c1a1bc12372862002e1',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator6_block.vhd': '1efff5d183bb127b0a2adfa3a5b8a7981eba0003e562069cb0018de01b1f5058',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator7.vhd': 'ee3f892670cc5b9748b9134d6106f72d5f3277e903aa0169951149f471027678',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator7_block.vhd': 'bd5c6eb0cf2f23582e84591422f03ba7dd3e080380e9dbd17cf21eeed3166924',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator8.vhd': 'f3c64ad516c0a110b651cb638f9d9563c29d0601a9c750bffc0e59fc1599755a',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator8_block.vhd': 'e6fb9297d7a40dfe35569a24682190e4aa3a37ed512beba8f08ea8d2a52910f5',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator9.vhd': 'e183d30fa16acf6175eb1ec07f45f9f4cfcc30634663c608ce5e4349e5638a46',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SDFCommutator9_block.vhd': '5d588080c024a4d7284c4754ee53dbb2cf799fd794956dcd272c4993adbe98ae',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/SimpleDualPortRAM_generic.vhd': '4b8ab4a30d15261ecf65d72fc883d5c6a25b828465a57d26f9cd60fbf68c35e6',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/TWDLROM_11_2.vhd': '4d75d3949a354d580ef8d413c246c0d97ab01f6b224c2efa01d5836a4d08220f',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/TWDLROM_3_1.vhd': 'c48bd9323fa67d9229636b9037568eab54c3854c664fa120830f96eef83c8c2a',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/TWDLROM_3_2.vhd': '534c1f76b5e2b711deaaa123c71917ef731b18f12f6a41b1e1f2b270b2e831f8',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/TWDLROM_5_1.vhd': '8e86665cb62054a17c489c593a9022e95ab52960fd0831a986653647e9518d77',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/TWDLROM_5_2.vhd': '7b1536155d64e0769801c8d6ed3efe8a2b35dcac053042360330cb6ad65fcd65',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/TWDLROM_7_1.vhd': '4e415fc359973be6943514503643538d726acba7077204db43575852bf9274df',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/TWDLROM_7_2.vhd': '49ca6848fe53a6d71a411ce186cafc8c2cbab57204a106917a5bf13eb0db85d8',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/TWDLROM_9_1.vhd': '58d4ffe103b01f59e307526e1327a9ce0761acb84baededdfd32aa42ef8b1cff',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/TWDLROM_9_2.vhd': '91c093849246006946a3ed8275fa0d2284822bb44f9dcdb49b51b365336c7a9e',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/vt_single_sync.vhd': '7e1bc79ae3b4240095cef438341660b34f306fc68267b10f66a467f29abb8a2f',
 'research/HELIX_RX72_M08M09_DIAGNOSTIC_BUILD_001/validation/ofdm_fifo_models.vhd': '84f9a7b80bc63628bcc71f9e4261726560304f23c6320e1e505f9e9bc244a009',
 'fpga/HELIX.tcl': '3c8c814ec24e88117b00589aac932975608ad1ca0b7e993a435d89447ada3a7a',
 'lib/radio_control.cpp': '5def6c8f1b14c3e0cf43b15b37a2249dd56786f9274854efc0db7ac8d969a8cb',
 'arm_baremetal_app/rx_driver.c': '985edeafd09d103fad7673db22d4a39862a6eb58013ec2419592fe6ed88b16a9',
 'fpga/IP_REPO/rx_controlled_buffer_1_0/hdl/rx_controlled_buffer_v1_0.v': '1a24037401da1fe9713b4ddea33d7b58a32085a09b7dbca2468cebe8adec81db',
 'fpga/IP_REPO/stream_manager_1_0/hdl/stream_manager_top.v': 'dbb6b124063eaea409dd57e1fbcab3577e62da55f8df1c18bb518a67dfbaec3a',
 'fpga/IP_REPO/stream_manager_1_0/hdl/packet_fragmentation.v': 'c7f070731305f125b06df5bb7be93e27009ffa0a2dbd79e52dfe525a730716cc',
 'fpga/IP_REPO/stream_manager_1_0/src/fifo_CCD/fifo_CCD.xci': '7a3df7561ac7076767a1e2c1a8ccc5e184be431b5e4d169e562e7461bb7342a4',
 'post_processing/helix_post_process.py': '84e60f3847d1e7afb3f4f164e1876a33a56736684fd910d803e027a95a428248',
 'tools/helix_live_monitor/python/helix_monitor/canonical.py': '03023178393c8520fc543b443c7891cfd8ace6ad098766656a3f04985e999cef',
 'tools/helix_live_monitor/config/canonical_sources.json': '40ffc099871748d5943e5fed1dcad35d461af7ac584c1f2af8eed829462989f6',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/FIFO_SYM_OFFSET/FIFO_SYM_OFFSET.xci': '54a569d59332a0404ea7013d8ee9eb169a61a7cc1a7522c1f820e5e04ab24ea3',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/FFT_SHIFT_FIFO/FFT_SHIFT_FIFO.xci': '3be2a5df10bc3dcb4be3c3f026997a2226b745cedc73d1fcd8054118af2204b8',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/FIFO_SYM_OFFSET/synth/FIFO_SYM_OFFSET.vhd': 'c3be7c4171f52c2648972eda4b877e90f5feab2335df02c7f6019255afe3cae3',
 'fpga/IP_REPO/5G_TESTBED/OFDM_DEMOD_V3_5G_IP/src/FFT_SHIFT_FIFO/synth/FFT_SHIFT_FIFO.vhd': '3275cd483e3f94fe681e13ec2262a782dd80d1e68a5dbc157b8fa57f47a59a8a',
 'HELIX/HELIX.srcs/sources_1/bd/design_1/ip/design_1_axis_combiner_0_0/design_1_axis_combiner_0_0.xci': '0b3d86ff09e6741e4095a6a9b351fe3d4655164f941d240edcf2bda8999be3c4',
}


def archive_reference(root, *, vendor_fifo=False):
    actual={str(p.relative_to(REPO)) for p in (REPO/ROOT).glob('*.vhd') if not p.name.endswith('_tb.vhd')}
    expected={name for name in REFERENCE_INPUTS if Path(name).parent==Path(ROOT) and name.endswith('.vhd')}
    if actual!=expected:raise ValueError('reference HDL inventory changed')
    rows=[]
    for name,digest in REFERENCE_INPUTS.items():
        source=REPO/name
        if sha256(source)!=digest:raise ValueError('pinned RX reference changed: '+name)
        target=root/'reference_archive'/name;atomic_bytes(target,source.read_bytes())
        rows.append(dict(original=descriptor(source),archive=descriptor(target)))
    binding=dict(schema='HELIX_RX72_REFERENCE_BINDING_V1',scope='reference RTL and full FFT with '+('regenerated vendor' if vendor_fifo else 'behavioral comparison')+' FIFO models; not deployed identity',
        files=rows,full_fft_hdl_included=True,vendor_fifo_model=vendor_fifo,
        behavioral_model_in_archive_but_not_compiled=vendor_fifo,firmware_executed=False,hardware_accessed=False,rf_operations=0)
    hdl=sorted(root/'reference_archive'/name for name in expected)
    if not vendor_fifo:hdl.append(root/'reference_archive'/FIFO_MODEL)
    bodies={path:re.sub(r'--[^\n]*','',path.read_text()).lower() for path in hdl}
    units={}
    for path,body in bodies.items():
        for name in re.findall(r'\b(?:entity|package)\s+(\w+)\s+is\b',body):
            if name in units and units[name]!=path:raise ValueError('duplicate reference unit '+name)
            units[name]=path
    dependencies={}
    for path,body in bodies.items():
        names=set(re.findall(r'\bentity\s+work\.(\w+)',body)+re.findall(r'\buse\s+work\.(\w+)\.all',body))
        if names-set(units):raise ValueError('missing reference dependencies '+str(names-set(units)))
        dependencies[path]={units[name] for name in names if units[name]!=path}
    ordered=[];pending=set(hdl)
    while pending:
        ready=sorted(path for path in pending if not dependencies[path]&pending)
        if not ready:raise ValueError('cyclic reference analysis order')
        ordered.extend(ready);pending.difference_update(ready)
    binding['compile_order']=[str(path.relative_to(root/'reference_archive')) for path in ordered]
    atomic_json(root/'REFERENCE_BINDING.json',binding)
    return ordered
