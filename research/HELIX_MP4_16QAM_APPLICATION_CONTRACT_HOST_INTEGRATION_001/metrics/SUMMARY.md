# 16QAM：兩個 application chunks 的實測時間

同一 process、一次初始化、兩個 distinct chunks。這是首筆與第二筆各一個樣本；不能稱為 warm steady-state 或長序列服務率。
有效資料 7708 bytes，12/12 CB 與 2/2 TB PASS，重建 SHA exact，原生影音 decode 至 EOS。

| Job／wire index | 有效 bytes | Offset | Padding |
|---|---:|---:|---:|
| JOB_000／0 | 5315 | 0 | 0 |
| JOB_001／1 | 2393 | 5315 | 2922 |

| 實測階段 ms | 首筆 | 第二筆 |
|---|---:|---:|
| MATLAB unpack | 4.163 | 1.678 |
| MATLAB ce_eq_ptrs | 418.428 | 138.955 |
| MATLAB demap | 47.099 | 6.860 |
| MATLAB ldpc_highlevel | 218.802 | 31.109 |
| MATLAB ldpc_crosscheck | 20.826 | 12.307 |
| MATLAB metrics | 23.000 | 5.564 |
| MATLAB save | 20.470 | 17.531 |
| MATLAB summary | 1.345 | 0.713 |
| MATLAB job_total | 755.883 | 216.055 |
| Python analysis_before_callback | 1.401 | 1.146 |
| Python callback_outer | 794.576 | 250.127 |
| Python submit_to_done_observed | 794.123 | 249.682 |
| Python post_callback_to_analysis_return | 0.663 | 0.667 |
| Python identity_crc_and_binding_gate | 1.693 | 1.671 |
| Python receipt_write | 0.078 | 0.073 |
| Python analysis_to_receipt | 798.417 | 253.689 |
| Python receipt_to_data_ready | 0.430 | 0.330 |
| Python analysis_to_data_ready | 798.847 | 254.019 |
| Python data_ready_to_accept | 0.116 | 0.113 |
| Python analysis_to_accept | 798.963 | 254.132 |
| Python preview_input_validation | 1.035 | 0.959 |
| Python preview_render | 707.529 | 324.975 |
| Python preview_recorded_active | 708.870 | 326.245 |
| Python summary_write | 0.104 | 0.110 |
| Python analysis_receipt_write | 0.033 | 0.031 |

首筆 analysis→整批 DATA_READY：1.053205s；7708×8／該 interval＝58.549 kbps，僅本輪有限 synthetic Host 服務。
Decoder 批次起點→DATA_READY：6.005810s；整批含退出與全部 preview：11.067211s。
MATLAB process wall：9.998143s；初始化：0.390763s；deferred render 合計：1.032504s。

| 外層階段 | Seconds |
|---|---:|
| prepare | 27.198996 |
| decode | 11.067505 |
| postprocess | 0.333338 |

| Postprocess 子階段 | Seconds |
|---|---:|
| source_validation | 0.057523 |
| archive_copy | 0.001718 |
| assembly_sha_and_native_av | 0.171467 |
| published_file_verification | 0.001519 |

Persistent receipt handoff 另計 0.099370s。所有子階段包含於其外層，不能重複加總。各 CLI 階段間人工排程間隔不計入 active stage；沒有以此模擬串流。

Ready／DONE 是輪詢觀測；startup 上下界保存在 JSON。Python 與 Java 各用自身 monotonic clock，不混起點。純 shutdown 與未單獨 probe 的 deferred placeholder 仍 N/A。
未新增 QPSK 時間基線，不沿用前輪115.350 kbps乘數。Live goodput、人工聽看、A/V同步、startup播放、buffer／underflow、stall與持續播放皆未資格。
