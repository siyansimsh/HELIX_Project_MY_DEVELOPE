# HELIX RX6 actual-IP simulation-only shadow-chain report

日期：2026-09-04  
基準 commit：`4439a768135ac33a480bd41ff81d130d798d99b2`  
工具：Vivado/XSim 2022.2  
範圍：固定 pre-HBF stimulus，actual HBF/vendor FIR/BRAM，R0/R1/R2-invalid/R2-valid/R3/R4-host；沒有 synthesis、implementation、bitstream、BOOT、板卡或 live RF。

## 1. Executive conclusion

1. **六種 lifecycle 在固定 input 與固定 clock phase 下皆可 bit-exact repeat。** 每種以兩個 fresh XSim process執行；12 個 PID全部不同。每一種的完整 event CSV、control CSV與simulation receipt，在rep1/rep2間都逐byte同SHA-256。這證明此 simulation boundary 的 input-conditioned determinism，不等於 live RX6 end-to-end reproducibility。

2. **最早 strict divergence 位於 resetless／retained PSS state，不在 HBF數值主路徑。** R1在correlation cycle 11出現一筆stale valid；R2-invalid與R4-host只把fresh-process R0的`X` state解析成`0`，沒有known-to-known數值差異。R2-valid與R3另有短暫pipeline-tail valid；都在真正PSS crossing前收斂。

3. **真正傳到packet boundary的known payload divergence只出現在R3 enable-only/no-reset。** PSS timing與CFO仍相同，但packet beat由R0的`00010001/00000000`變成`076B0D1B/1DA721C7`。後者可精確反查到prior replay寫入packet BRAM的word；兩次R3都逐bit重現。這是固定prior state造成的deterministic stale-data effect，不是XSim隨機性。

4. **R2-valid full-ring zero prime清除了這個packet residue。** 131,072 pre-HBF valid-zero beats等於32,768 HBF scalar samples，再repack成16,384個64-bit words，恰好覆寫16K packet RAM一圈；packet payload回到R0值。R4-host hard reset也在本fixture讀址下回到R0值，但RAM沒有reset port，所以不能由這次相等推論BRAM已被清除。

5. **所有 lifecycle 都有同一個PSS與CFO結果。** Raw comparator crossing各1次：cycle 44844、`TH_ind=0`；accepted trigger各1次：cycle 44867、cell 0、threshold `0x003A405`。CFO各1次：cycle 68922、19-bit Q15 `0x7FC9A = -870 = -0.0265503 rad`，以30-kHz SCS換算約`-127 Hz`。

6. **production `packet_sync` 在實際LOW sparse-valid cadence下不能形成frame。** 每個run只有1個internal/visible valid sync beat、0 TLAST、observed incomplete length 1。Frozen FSM在任何`b0_validOut=0` clock將`lock`設回1，而FILTER repacker約每8個ADC clocks才valid一次。這是直接RTL+simulation evidence；尚不能把它升格為live RX6不穩定的唯一root cause。

## 2. Safety and provenance boundary

| Item | Evidence |
|---|---|
| Frozen commit | `4439a768135ac33a480bd41ff81d130d798d99b2` |
| Accepted matrix | `runs/actual_matrix_003/` |
| Simulator | Vivado/XSim 2022.2, SW build 3671981 |
| XCI customization part | `xczu28dr-ffvg1517-2-e` |
| HELIX hardware part | `xczu48dr-fsvg1517-2-e` |
| Frozen tracked diff before/after | both zero-byte patches |
| Source input hash comparison | `source_inputs_diff.txt` empty; all after-hashes verify |
| Matrix artifact hash check | all entries in `output_files.sha256` verify |
| Hardware actions | none |

所有新檔只在`research/helix_rx6_shadow_chain_20260904/`。沒有修改`fpga/`、`arm_baremetal_app/`、`lib/`或`experiments/`的tracked content；沒有生成或覆寫XSA、checkpoint、bitstream、BOOT.bin。

## 3. Stimulus

| Field | Value |
|---|---|
| Accepted pre-HBF file | `stimulus/pre_hbf_ssb_iq_s16.txt` |
| SHA-256 | `d734945c298e948bb69a30e03031790405ff7aba6904a47000a64220bf5a0820` |
| Beats / bytes | 100,608 / 1,264,617 |
| Beat layout | signed int16 text: `I0 I1 Q0 Q1` |
| Source | `results/host_validation_20260730/bw_low_ssb_pss_chain_audit_2_int16/ssb_iq_s16.txt` |
| Source SHA-256 | `2390e57faceb1b843d4bfa529c0abcc65a674f787685c7bdef6c884baaa6f651` |
| Generator | actual `FIR_UPSAMPLE_X8.xci`, regenerated and simulated in XSim 2022.2 |
| Generator receipt | `runs/pre_hbf_fixture_003/fixture_receipt.txt` |

Boundary要精確稱為**post-CFO-correction、pre-HBF**。它是host-only生成的synthetic SSB，不是RFDC/ADC live capture。先前也成功生成495,104-beat full-slot fixture，SHA `bf8bc8e049ad66098bbb66a3e387718ab3faf2cac5f1046a004e35f1f15f681a`；`actual_matrix_002`因預估runtime過長而人工中止並保留，不是compile/design failure。短fixture含足夠PSS後樣本，可走到tap-751 endSSB與CFO；但repack只有12,568 beats，小於continuous-valid nominal frame 15,474 beats，所以不能單獨證明名義TLAST長度。

## 4. Actual shadow topology與block mapping

實際HELIX LOW path是分叉，不是把FILTER repacker串到PSS：

```text
fixed pre-HBF SSR2 I/Q
          |
       HBF_x8
       /     \
 M00/M01     ping-pong repacker -> M02/M03 -> packet_sync
 detector                                      ^
   |                                           |
 HBF_DS8 -> registered LOW mux -> PSS trigger--+
                              \-> CP/endSSB/CFO
```

| Logical stage | Frozen implementation used | Origin / fidelity |
|---|---|---|
| First HBF | `HBF_x8` | MATLAB 9.10 / HDL Coder 3.18 generated VHDL |
| Packet repacker | FILTER ping-pong process transcribed exactly | Hand-written wrapper glue; first scalar low16, second high16 |
| LOW detector decimation | `HBF_DS8`, Stage 2/3/4 hierarchy | MathWorks-generated decimator VHDL |
| LOW mux | registered `BW=1` behavior from `SSB_TOP_v3` | one register, no reset |
| PSS prefilter | I/Q各例化一次同一個regenerated `PSSPrefilter` XCI model | Xilinx FIR Compiler 7.2 Rev.18；no reset port |
| PSS0 correlation | `PSS0_CORRELATOR` + six regenerated FIR XCIs | frozen glue + actual vendor simulation models |
| Dynamic threshold | `PSS_THRESHOLD` | frozen fixed-point RTL |
| Crossing/index | production `PSS_TH_COMPARE` | frozen RTL; declared reset unused |
| CP/CFO | `CP_correlation_CFO` + `CORDIC_rot` | frozen fixed-point RTL |
| endSSB | production 822-entry shift/tap 751 | transcribed exact active behavior; no reset |
| Packet memory/FSM | regenerated `PACKET_SYNC_MEM` + active `packet_sync.vhd` | Block Memory Generator 8.4 Rev.5 + frozen FSM |
| Host control bridge | functional UDP 4FF -> reset register -> ADC 4FF; enable ADC 4FF | topology mirror, not XPM/netlist timing model |

八個XCI都在每個lifecycle自己的project下重新生成，未執行`upgrade_ip`。R0另例化untouched `PSS_DETECTION_TOP`作public threshold/cell output assertion guard；兩次均PASS。補做的`equiv=false` R0 control，event與control hashes都和正式R0逐byte相同，排除reference instance影響被量測path。

限制：這是probe-rich steady-LOW/post-config composition，不是完整FILTER/SSB AXI wrapper direct instantiation。AXI register/config synchronizer startup沒有納入；LOW config固定為FILTER=1、delay=10447、slotLength=15472。XSim提示BRAM behavioral model不精確模擬memory collision；本研究也沒有做cross-part synthesis/timing。

## 5. Lifecycle definitions

共同preamble：global UDP/ADC reset 20 ADC clocks，release後20 clocks；再施加direct DUT reset 20 clocks，falling edge解除，等待8 clocks。每個target結束另drain 8,192 ADC clocks。

| Lifecycle | Exact sequence | Diagnostic meaning |
|---|---|---|
| R0 | common preamble -> target A | fresh-process reference |
| R1 | dirty A -> direct reset -> target A | direct reset是否恢復R0 |
| R2-invalid | R1 preparation -> 131,072 clocks `raw_valid=0` -> target A | elapsed time/valid pipeline drain |
| R2-valid | R1 preparation -> 131,072 valid-zero beats -> 128 idle clocks -> target A | valid-gated histories與完整16K packet RAM prime |
| R3 | dirty A -> no reset -> input idle + scratch visible-enable low 80 clocks -> enable high -> target A | enable-only counterfactual，不是正常Host API |
| R4-host | dirty A -> modeled `enableRX(0)` -> 10-us hard reset -> 100-us rearm profile -> target A | actual source order + functional CDC topology |

R0–R3的20-cycle direct reset是internal matrix abstraction。只有R4包含Host GPIO/dual-clock propagation。R3直接遮罩visible valid，故是診斷control；production enable實際還有ADC 4FF。

## 6. Results

### 6.1 Within-lifecycle bit-exact equality

| Lifecycle | XSim PIDs | Event SHA-256 | Control SHA-256 | Receipt SHA-256 | rep1=rep2 |
|---|---|---|---|---|---:|
| R0 | 254050 / 257282 | `e440f625…fc0f` | `f526c13d…4673` | `c0f19db4…5755` | true |
| R1 | 254052 / 256713 | `e2ca5e97…f710` | `71c4228a…d09` | `7d55a1a1…dcf` | true |
| R2-invalid | 254051 / 258001 | `2635fc55…df0` | `71c4228a…d09` | `163b4209…12c6` | true |
| R2-valid | 260246 / 268989 | `7e638ec3…5f04` | `71c4228a…d09` | `64213818…5523` | true |
| R3 | 260243 / 266525 | `e03ac9f5…0ec8` | `927facf5…3592` | `14f7383b…048b` | true |
| R4-host | 260244 / 267244 | `2635fc55…df0` | `f542880b…e09f` | `ba1c1c47…06bb` | true |

這裡的bit-exact是完整valid-qualified event rows、control transition rows與receipt metrics；不是只比較event counts。

### 6.2 Cross-lifecycle first divergence與convergence

Strict comparison把`X→0`也算不同；known-value supplement則分離known valid/payload差異。Cycle皆相對target開始，缺event代表valid=0。

| vs R0 | Strict first | Strict stage convergence | First known difference | Known convergence | High-level effect |
|---|---|---|---|---:|---|
| R1 | correlation@11 | correlation 4298; compare 44685 | correlation@11 stale valid | 15 | PSS/CFO/packet相同 |
| R2-invalid | compare@204 | correlation 4298; compare 44685 | none；只有`X→0` | equal from target cycle 0 | 所有known observables同R0 |
| R2-valid | correlation@8 | HBF 85; repack 86; mux 105; prefilter 125; correlation 4298; threshold 131; compare 44685; CP 112 | correlation@8 | 173 | PSS/CFO/packet相同 |
| R3 | prefilter@9 | HBF 85; repack 86; mux 105; prefilter 125; correlation 4298; threshold 131; compare 44685; CP 112; packet 44872 | prefilter@9 | 44872* | packet payload stale |
| R4-host | compare@204 | correlation 4298; compare 44685 | none；只有`X→0` | equal from target cycle 0 | 所有known observables同R0 |

`*` R3 packet convergence=44872只表示其後都沒有packet valid，不能證明下一frame的RAM payload已恢復。

Supplement的count單位是stage×target-cycle occurrence，不是單純unique cycle：R1=2/2、R2-invalid=0/0、R2-valid=31/31、R3=37/36（兩個packet stage同在cycle 44871）、R4-host=0/0，格式為`occurrences/unique target cycles`。每個candidate另有1519個X-resolution stage-cycle occurrences；known convergence不代表strict trace已相等。

重要signature：

- R1 correlation在cycle 11比R0多一筆known-zero valid，compare在cycle 14多一筆；這是reset後retained vendor-FIR/comparator pipeline residue。
- R2-invalid的長valid-low interval把extra valid排出target window，但不改寫valid-gated histories；剩餘strict differences都是R0 `X`對candidate `0`。
- R2-valid/R3在HBF/repacker/LOW/PSS/CP都有短暫extra valid，已在真正PSS前收斂。
- R0的前128 correlation values為`XXXX`、前1391 comparator offsets為`X`；dirty/primed/hard-reset lifecycles把它們變成`0`。這是XSim initialization evidence，不是已證明的silicon bit值。

### 6.3 PSS crossing count與index

| Lifecycle | Raw crossings | Raw comparator event index | Cycle / input index at event | `TH_ind` | Accepted triggers | Accepted cycle / input index | Cell / threshold |
|---|---:|---:|---|---|---:|---|---|
| R0 | 1 | 1395 | 44844 / 44842 | 0 | 1 | 44867 / 44865 | 0 / `003A405` |
| R1 | 1 | 1396 | 44844 / 44842 | 0 | 1 | 44867 / 44865 | 0 / `003A405` |
| R2-invalid | 1 | 1395 | 44844 / 44842 | 0 | 1 | 44867 / 44865 | 0 / `003A405` |
| R2-valid | 1 | 1397 | 44844 / 44842 | 0 | 1 | 44867 / 44865 | 0 / `003A405` |
| R3 | 1 | 1398 | 44844 / 44842 | 0 | 1 | 44867 / 44865 | 0 / `003A405` |
| R4-host | 1 | 1395 | 44844 / 44842 | 0 | 1 | 44867 / 44865 | 0 / `003A405` |

`input index at event`是pipeline output發生時正在輸入的beat，不是已回推latency的causal source index。Comparator event-index差異是先前residual valid造成的ordinal offset；crossing physical cycle與accepted trigger完全相同。

### 6.4 CP / endSSB / CFO

| Lifecycle | CP events | CP difference vs R0 | endSSB | CFO event |
|---|---:|---|---|---|
| R0 | 3143 | reference | cycles 68905–68936, 32 clocks | cycle 68922, `7FC9A` |
| R1 | 3143 | exact | same | same |
| R2-invalid | 3143 | exact | same | same |
| R2-valid | 3144 | extra zero event@111；cycle143後exact | same | same |
| R3 | 3144 | extra zero event@111；cycle143後exact | same | same |
| R4-host | 3143 | exact | same | same |

與endSSB window重疊的CP event皆為cycle 68911、`Re=0x00629BC526`、`Im=0xFFFD082E81`。endSSB會保持32個physical clocks，因shift register只在LOW valid時移位；期間只有一次CP-valid overlap，所以CORDIC只啟動一次。

CFO port是`s[19 15]` CP phase angle。`0x7FC9A`按19-bit two's complement為`-870`，Q15為`-0.02655029296875 rad`（約`-1.521°`）；依HELIX MATLAB `SCS*angle/(2*pi)`，30-kHz SCS約為`-127 Hz`。

### 6.5 packet_sync valid/TLAST/frame length

| Lifecycle | internal valid/sync/TLAST | visible valid/sync/TLAST | Packet cycle | I / Q | Frame result |
|---|---|---|---:|---|---|
| R0 | 1 / 1 / 0 | 1 / 1 / 0 | 44871 | `00010001` / `00000000` | incomplete `[1]` |
| R1 | 1 / 1 / 0 | 1 / 1 / 0 | 44871 | same as R0 | incomplete `[1]` |
| R2-invalid | 1 / 1 / 0 | 1 / 1 / 0 | 44871 | same as R0 | incomplete `[1]` |
| R2-valid | 1 / 1 / 0 | 1 / 1 / 0 | 44871 | same as R0 | incomplete `[1]` |
| R3 | 1 / 1 / 0 | 1 / 1 / 0 | 44871 | `076B0D1B` / `1DA721C7` | incomplete `[1]`, stale payload |
| R4-host | 1 / 1 / 0 | 1 / 1 / 0 | 44871 | same as R0 | incomplete `[1]` |

R3 word精確匹配同一target較後方cycle 61901的FILTER repack word；因packet output早17,030 cycles，不可能由當次target因果產生，但相同fixture已在prelude replay過，所以是prior-replay RAM evidence。Internal與visible payload相同，也排除visible-enable gate產生資料差異。

不可把`[1]`寫成「完成frame長度1」：complete frame list為空。名義continuous-valid FSM長度為`slotLength+2 = 15474` beats，但LOW branch的下一個fabric clockvalid=0即令`lock<=1`，實測因此只有trigger beat、無TLAST。

## 7. Actual Host enable=0 + hard-reset sequence

Firmware source順序是：enable bit6=0；hard-reset bit1=1；`usleep(10)`；hard-reset=0。`enableRX(1)`只設enable=1，不pulse reset。Host用unacknowledged send，所以return不代表remote已完成。

R4 functional trace以enable falling edge為`t0`：

| Event | Absolute time / ADC cycle | Relative timing |
|---|---|---|
| enable 1→0 | 409555.200 ns / 100677 | `t0` |
| hard reset 0→1 | 409555.201 ns / 100677 | +1 ps |
| enable_sync/visible 1→0 | 409568.274 ns / 100681 | +13.074 ns |
| stream reset assert | 409577.600 ns / 100683 | +22.400 ns |
| `rx_rst_out` assert | 409584.000 ns / 100684 | +28.800 ns |
| DUT reset assert | 409596.750 ns / 100688 | +41.550 ns |
| hard reset 1→0 | 419555.201 ns / 103135 | exact 10-us pulse |
| stream reset release | 419580.800 ns / 103142 | +25.599 ns from GPIO release |
| `rx_rst_out` release | 419587.200 ns / 103143 | +31.999 ns |
| DUT reset release | 419599.962 ns / 103147 | +44.761 ns |
| enable 0→1 | 509555.201 ns / 125259 | 100000.001 ns from disable |
| enable_sync/visible 0→1 | 509567.850 ns / 125263 | +12.649 ns |

DUT看到的reset-high為10,003.212 ns。100-us disable/rearm與再等待100-us才replay，是default experiment-runner的idealized source-order profile，不是有ACK的板上量測。完整`configure_radio()`另有`changeRXsplit`的2-us reset pulse，本R4未包含。ADC period使用4069 ps近似245.76 MHz；UDP 6400 ps為156.25 MHz。沒有模擬metastability、PS/UDP delivery jitter。

## 8. Reset/state/streaming interpretation

| Block | Frozen reset/state fact | Matrix observation |
|---|---|---|
| `HBF_x8` / `HBF_DS8` | generated pipeline有reset；CE固定1 | R1/R2-invalid/R4 HBF exact；R2-valid/R3有有限pipeline-tail valid |
| FILTER repacker | reset pointers/data/valid | direct/hard-reset cases回到R0 cadence；R3有8個extra valids |
| LOW mux | register無reset | extra valid有限，cycle105前收斂 |
| Vendor PSS FIR | XCI無ARESETn/ACLKEN | R1有stale correlation valid；invalid prime只排時間pipeline |
| Correlator | histories/valid非完整reset | strict differences到4297；real crossing前收斂 |
| Dynamic threshold | reset accumulator，不清完整history | R2-valid/R3各1/2 extra valids，但final threshold相同 |
| Comparator | `rst_n`未使用 | R0 `TH_ind=X`，other lifecycle為0直到真peak；strict convergence44685 |
| CP | partial reset，large histories retained | 本fixture已知CP values仍相同；R2-valid/R3只多一個zero event |
| endSSB | 822-entry history無reset | event window本matrix相同；不能推論已被reset |
| Packet BRAM | RAM無reset/init；control addresses有reset | R3讀prior word；R2-valid full-ring zero prime恢復R0 payload |
| Packet FSM | invalid clock立即relock；無backpressure | LOW cadence只輸出1 beat、無TLAST |
| Host enable | 只gatepost-packet visible valid，TLAST不gate | target開始時皆enable high；internal/visible counts相同 |

本結果支持把reproducibility拆成兩題：

- **同一input + 同一lifecycle：** 此XSim boundary完全deterministic。
- **同一input + 不同prior lifecycle：** intermediate valid/state與packet RAM payload可以不同；R3差異已傳到packet data，但PSS/CFO timing在本fixture未變。

## 9. Evidence table

| Claim | Source / path | File / line or artifact | Confidence | Interpretation |
|---|---|---|---:|---|
| HELIX LOW path在FILTER後分叉 | frozen repo | `fpga/HELIX.tcl:1166-1184` | High | detector走M00/M01；packet走M02/M03 |
| SSR2 lane order與repacker相位 | frozen RTL | `FILTER_DS_x8_v3_v1_0.vhd:245-318` | High | low16先、high16後；repack每兩個scalar一次valid |
| HBF是MathWorks HDL Coder output | source header | `HBF_x8.vhd:1-7` | High | MATLAB 9.10 / HDL Coder 3.18 actual RTL |
| LOW mux無reset且PSS/CP共用輸出 | frozen RTL | `SSB_TOP_v3.vhd:169-265` | High | retained mux state是lifecycle候選 |
| Public PSS energy其實是threshold | frozen RTL | `SSB_TOP_v3.vhd:222-240` | High | correlation必須從internal path觀測 |
| PSS comparator忽略reset | frozen RTL | `PSS_TH_COMPARE.vhd:26-128` | High | 解釋R0 X與dirty 0的差異 |
| CP/endSSB有retained histories | frozen RTL | `CP_correlation_CFO.vhd:92-252`; `SSB_TOP_v3.vhd:293-307` | High | 本run相等不代表state已清除 |
| Active packet file是`packet_sync.vhd` | IP metadata | `component.xml:2400-2413` | High | 沒有誤用`packet_sync_new.vhd` |
| Invalid gap令packet relock | frozen RTL | `packet_sync.vhd:168-204` | High | LOW cadence單beat、無TLAST的直接機制 |
| Packet RAM無reset/init | XCI + RTL | `PACKET_SYNC_MEM.xci:48,54-62`; `packet_sync.vhd:115-147` | High | R3 stale payload，R2-valid full-ring清除 |
| Actual FIR/BRAM models已生成並compile | new reports | `actual_matrix_003/projects/r0/reports/ip_receipt.tsv`; `simulation_compile_order.txt` | High | 7 FIR Compiler Rev.18 + BRAM Rev.5 |
| 每 lifecycle可repeat | new hashes | `actual_matrix_003/analysis/summary.json` | High for XSim | 12 unique PIDs；event/control/receipt全部pair-equal |
| R3 stale word來自prior replay | new raw traces | R3 packet row + same 64-bit FILTER repack row | High for this trace | known-to-known lifecycle payload divergence |
| Host command order | firmware source | `arm_baremetal_app/rx_driver.c:12-20` | High | enable low後10-us reset pulse |
| Host沒有remote completion ACK | host source | `radio_control.cpp:244-249`; `cmd_manager.cpp:21-43` | High | 100-us profile不能當板上實測 |
| Enable只gate visible valid | block design | `fpga/HELIX.tcl:488-561,1225,1234,1249` | High | 不可用enable代替state reset |
| R4 CDC transition可repeat | new control traces | `r4_host_rep{1,2}/trace/control.csv` | High for functional mirror | 兩份control SHA完全相同 |

## 10. Commands and artifacts

Fixture generation：

```bash
/home/lab609/Xilinx/Vivado/2022.2/bin/vivado \
  -mode batch -nojournal -nolog \
  -source research/helix_rx6_shadow_chain_20260904/scripts/generate_pre_hbf_fixture.tcl \
  -tclargs \
  research/helix_rx6_shadow_chain_20260904/runs/pre_hbf_fixture_003 \
  results/host_validation_20260730/bw_low_ssb_pss_chain_audit_2_int16/ssb_iq_s16.txt \
  research/helix_rx6_shadow_chain_20260904/stimulus/pre_hbf_ssb_iq_s16.txt \
  /home/lab609/HELIX_Project_My_Develope 25152 100608
```

Accepted matrix：

```bash
research/helix_rx6_shadow_chain_20260904/scripts/run_shadow_matrix.sh \
  research/helix_rx6_shadow_chain_20260904/runs/actual_matrix_003 \
  research/helix_rx6_shadow_chain_20260904/stimulus/pre_hbf_ssb_iq_s16.txt \
  d734945c298e948bb69a30e03031790405ff7aba6904a47000a64220bf5a0820 \
  100608
```

Known/X post-analysis：

```bash
python3 research/helix_rx6_shadow_chain_20260904/scripts/classify_known_differences.py \
  research/helix_rx6_shadow_chain_20260904/runs/actual_matrix_003 \
  research/helix_rx6_shadow_chain_20260904/post_analysis/known_value_002
```

R0 no-equivalence control：

```bash
/home/lab609/Xilinx/Vivado/2022.2/bin/vivado \
  -mode batch -nojournal -nolog \
  -source research/helix_rx6_shadow_chain_20260904/scripts/run_shadow_case.tcl \
  -tclargs \
  research/helix_rx6_shadow_chain_20260904/runs/actual_matrix_003/projects/r1/project/helix_rx6_shadow.xpr \
  research/helix_rx6_shadow_chain_20260904/runs/r0_no_equiv_control_001 \
  r0_no_equiv_control 0 \
  research/helix_rx6_shadow_chain_20260904/stimulus/pre_hbf_ssb_iq_s16.txt \
  100608 false
```

Key artifacts：

- `rtl/helix_rx6_shadow_chain.vhd`：actual-leaf shadow composition。
- `tb/helix_rx6_shadow_matrix_tb.vhd`：six lifecycle + Host CDC functional model。
- `scripts/prepare_shadow_project.tcl`：case-local 7 FIR + 1 BRAM generation。
- `scripts/run_shadow_matrix.sh`：non-overwrite 2×6 runner與hash gates。
- `runs/actual_matrix_003/analysis/summary.json`：primary machine-readable result。
- `runs/actual_matrix_003/analysis/summary.md`：compact result table。
- `post_analysis/known_value_002/known_value_summary.json`：修正stage-cycle/unique-cycle標示後的strict vs known/X classification。
- `stimulus/STIMULUS_MANIFEST.md`：fixture provenance。
- `FINAL_VERIFICATION.md`：final hash、process/status與frozen-tree safety receipts。
- 每個case的`trace/events.csv`、`trace/control.csv`、`receipt/`與XSim compile/elaborate/simulate logs。

Preserved non-accepted attempts：

- `fixture_generation/`：最初缺relative coefficient的fixture-generation failure。
- `runs/actual_matrix_001/`：舊Tcl `save_project` preparation failure。
- `runs/actual_matrix_002/`：full 495,104-beat run compile/elaboration成功後因runtime人工停止。
- `post_analysis/known_value_001/`：保留的第一版supplement；數值正確但將stage-cycle occurrences簡稱為cycles，已由`known_value_002`取代。

## 11. Next steps

高價值、低風險：

1. 在不改frozen RTL下，取得多份SHA-pinned post-CFO/pre-HBF capture（live success/failure各數份），逐份跑同一R0/R4 shadow replay；比較最早known divergence，而不是CRC終點。
2. 對同一capture各跑兩個fresh R4 processes，先確認input-conditioned determinism；再把capture間差異定位到HBF、PSS crossing、CP/CFO或packet boundary。
3. 加一個simulation-only causal-latency calibration impulse，將目前的`input index at event`回推成真正causal source index。
4. 以assertion固定三個invariants：LOW repack cadence；PSS trigger只在aligned valid；packet active期間valid gap不得默默取消frame。這些只放scratch harness。

中風險：

1. 在隔離workspace direct-instantiate完整FILTER/SSB AXI wrappers，實際寫LOW registers，與本probe-rich composition做public-output equivalence。
2. 以完整slot或至少15,474 repack beats的pinned stimulus，分開驗證continuous-valid nominal TLAST與production sparse-valid行為。
3. 對packet BRAM使用vendor behavioral與post-reset address sweep，建立哪些read addresses會暴露stale data的map。

需要重新開啟RTL修改：

1. 修正`packet_sync`把invalid clock當frame abort的FSM semantics，或明確把valid cadence轉成block期待的clock-enable語意。
2. 定義並實作PSS FIR/correlator/threshold/comparator/endSSB/CP histories的完整reset或可證明flush protocol。
3. 定義packet RAM reset policy（generation tag、valid bitmap或bounded overwrite），再做out-of-context timing與CDC gate；未通過前不要部署到frozen RX6。

## 12. Bottom line

這條simulation-only shadow path確實能幫助reproducibility diagnosis：它已證明「相同input + 相同lifecycle」可bit-exact repeat，也找到「相同input + 不同prior lifecycle」在PSS intermediate state與packet RAM的可重現差異。最直接的實作問題是LOW sparse-valid與packet FSM不相容，以及enable-only lifecycle可讀出prior-replay BRAM word。下一個最有價值的動作不是改bitstream，而是把真實、SHA-pinned的post-CFO/pre-HBF captures送進同一harness，判斷live run差異是否已存在於input，或首次出現在這條shadow chain內。
