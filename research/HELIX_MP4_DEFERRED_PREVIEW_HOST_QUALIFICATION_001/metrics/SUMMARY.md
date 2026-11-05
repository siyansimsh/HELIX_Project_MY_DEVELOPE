# Deferred preview：同12筆工作實測比較

12/12 numerical CRC／TB／chunk identity通過；12/12 preview完成。每筆receipt與不可變PENDING先保存，DATA_READY發布後才ACCEPT；全批DATA_READY與全部ACCEPT都早於第一張render。
分子為**27,831 serviced bytes**，來源唯一容量**11,901 bytes**，沒有新增媒體交付或RF。比較原12筆相同順序／raw／有效長度，使用實際interval，沒有用median相減估計。

| Job | Source | Bytes | 舊inline到receipt ms | 新到receipt ms | 新到DATA_READY ms | 新render ms |
|---|---|---:|---:|---:|---:|---:|
| JOB_000 | S0 | 2624 | 1359.499 | 757.318 | 757.645 | 650.521 |
| JOB_001 | L1 | 1569 | 541.782 | 250.173 | 250.494 | 299.609 |
| JOB_002 | S2 | 2460 | 510.718 | 201.514 | 201.822 | 297.595 |
| JOB_003 | L0 | 2624 | 476.186 | 160.758 | 161.075 | 302.745 |
| JOB_004 | S1 | 2624 | 475.200 | 179.186 | 179.497 | 287.202 |
| JOB_005 | S2 | 2460 | 441.970 | 132.161 | 132.469 | 297.204 |
| JOB_006 | L1 | 1569 | 445.578 | 141.889 | 142.234 | 287.353 |
| JOB_007 | S0 | 2624 | 465.240 | 122.751 | 123.061 | 289.862 |
| JOB_008 | L0 | 2624 | 468.962 | 144.342 | 144.690 | 291.375 |
| JOB_009 | S1 | 2624 | 432.592 | 134.300 | 134.617 | 310.808 |
| JOB_010 | S2 | 2460 | 427.632 | 135.732 | 136.042 | 292.589 |
| JOB_011 | L1 | 1569 | 448.262 | 140.506 | 140.814 | 315.645 |

| 實際全工作清單邊界 | 舊inline s | 新deferred s |
|---|---:|---:|
| 首analysis至最後有效資料邊界 | 6.495618 | 2.505968 |
| 後11筆analysis至最後有效資料邊界 | 5.135947 | 1.748207 |
| MATLAB process wall | 15.587126 | 11.670466 |
| 整批含全部preview | 15.617398 | 15.639951 |

舊資料邊界是inline preview之後的最後JOB_RECEIPT保存；新邊界是最後ACCEPT後整批DATA_READY保存。另提供相同receipt邊界的逐job比較，避免混稱同一事件。
新批次從輸入驗證前至DATA_READY為7.870026s；DATA_READY至process exit觀測為3.827526s。接著才render。純shutdown仍N/A。

| Host服務速率邊界 | 舊inline kbps | 新deferred kbps |
|---|---:|---:|
| 同12筆首analysis至資料可用 | 34.277 | 88.847 |
| 後11筆資料可用 | 39.264 | 115.350 |

| 後11筆分布 | n | Min ms | Median ms | P90 ms | Max ms |
|---|---:|---:|---:|---:|---:|
| formal_to_receipt | 11 | 122.751 | 141.889 | 201.514 | 250.173 |
| formal_to_data_ready | 11 | 123.061 | 142.234 | 201.822 | 250.494 |
| formal_to_accept | 11 | 123.167 | 142.344 | 201.928 | 250.624 |
| receipt_to_pending_and_ready_begin | 11 | 0.270 | 0.274 | 0.307 | 0.309 |
| data_ready_write | 11 | 0.037 | 0.038 | 0.039 | 0.040 |
| data_ready_to_accept | 11 | 0.103 | 0.106 | 0.114 | 0.131 |
| submit_to_complete_observed | 11 | 118.788 | 135.364 | 197.602 | 244.429 |
| deferred_preview_render | 11 | 287.202 | 297.204 | 310.808 | 315.645 |

| MATLAB stage | 首次ms | 後11筆median ms | P90 ms |
|---|---:|---:|---:|
| unpack | 2.736 | 0.924 | 1.365 |
| ce_eq_ptrs | 412.518 | 82.930 | 122.912 |
| demap | 46.013 | 0.909 | 7.019 |
| ldpc_highlevel | 200.623 | 9.194 | 21.199 |
| ldpc_crosscheck | 14.851 | 7.783 | 11.011 |
| metrics | 21.025 | 1.968 | 4.110 |
| save | 17.759 | 14.781 | 15.579 |
| summary | 1.597 | 0.298 | 0.656 |
| job_total | 718.641 | 121.548 | 178.608 |

原inline preview active合計3.947776s，新deferred render合計3.922508s。這些preview工作仍存在；新整批wall包含其成本。

MATLAB／Python各用自己的monotonic clock相減，不混起點；stage與callback、receipt與formal service、render與whole-wall都是包含關係，不能重複加總。P90使用(n−1)×0.9線性插值。
版本／CPU affinity／load average與source hash對照完整保存於SUMMARY.json。不同日期的順序實驗不是等負載控制試驗；同一輸入不代表沒有排程、cache、繪圖warm-up差異。
有限重播服務速率不等於live goodput。首次播放、buffer／underflow、stall、A/V sync與連續播放仍N/A。
