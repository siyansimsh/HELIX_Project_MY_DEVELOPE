# Persistent MATLAB Host replay timing

12／12 jobs CRC／TB bytes／chunk identity通過；1個MATLAB process、1次decoder初始化。
共處理 **27,831 application bytes**；來源檔案唯一容量 **11,901 bytes**；沒有新的媒體交付、RF或assembly。

所有內層與外層耗時分別使用Java／Python的monotonic clock，各自相減，不混用起點。

| Job | Source | Valid bytes | MATLAB job ms | Python formal validated service ms | Preview ms | Gate ms | Receipt ms |
|---|---|---:|---:|---:|---:|---:|---:|
| JOB_000 | S0 | 2624 | 666.088 | 1359.499 | 649.421 | 1.024 | 0.071 |
| JOB_001 | L1 | 1569 | 217.767 | 541.782 | 296.673 | 1.065 | 0.074 |
| JOB_002 | S2 | 2460 | 183.841 | 510.718 | 299.821 | 1.058 | 0.071 |
| JOB_003 | L0 | 2624 | 138.099 | 476.186 | 317.560 | 1.126 | 0.080 |
| JOB_004 | S1 | 2624 | 172.218 | 475.200 | 275.505 | 1.051 | 0.070 |
| JOB_005 | S2 | 2460 | 124.846 | 441.970 | 293.332 | 1.095 | 0.068 |
| JOB_006 | L1 | 1569 | 124.661 | 445.578 | 300.299 | 1.112 | 0.073 |
| JOB_007 | S0 | 2624 | 129.044 | 465.240 | 317.244 | 1.069 | 0.076 |
| JOB_008 | L0 | 2624 | 123.254 | 468.962 | 319.406 | 1.663 | 0.091 |
| JOB_009 | S1 | 2624 | 117.951 | 432.592 | 289.847 | 1.065 | 0.075 |
| JOB_010 | S2 | 2460 | 119.718 | 427.632 | 284.333 | 1.058 | 0.072 |
| JOB_011 | L1 | 1569 | 121.580 | 448.262 | 304.335 | 1.109 | 0.071 |

第一個job n=1；後續同process n=11。後者是有限saved-input replay，不代表長時間steady state。完整stage／Python分項見PER_JOB.csv。

| MATLAB stage | First ms | Later n | Later min ms | Median ms | P90 ms | Max ms |
|---|---:|---:|---:|---:|---:|---:|
| unpack | 2.684 | 11 | 0.876 | 1.114 | 1.529 | 2.588 |
| ce_eq_ptrs | 370.788 | 11 | 81.994 | 86.957 | 124.467 | 149.827 |
| demap | 43.259 | 11 | 0.628 | 0.943 | 7.147 | 12.768 |
| ldpc_highlevel | 195.730 | 11 | 7.590 | 10.146 | 22.725 | 27.444 |
| ldpc_crosscheck | 14.439 | 11 | 6.090 | 8.662 | 11.321 | 13.288 |
| metrics | 19.389 | 11 | 1.586 | 2.155 | 4.001 | 11.586 |
| save | 17.280 | 11 | 14.071 | 15.520 | 16.371 | 16.563 |
| summary | 1.140 | 11 | 0.306 | 0.629 | 0.858 | 2.090 |
| job_total | 666.088 | 11 | 117.951 | 124.846 | 183.841 | 217.767 |

| Python stage | Later n | Min ms | Median ms | P90 ms | Max ms |
|---|---:|---:|---:|---:|---:|
| archive_preparation | 11 | 1.375 | 1.474 | 1.549 | 1.610 |
| formal_analysis_before_callback | 11 | 1.119 | 1.139 | 1.230 | 1.847 |
| matlab_callback_outer | 11 | 139.044 | 145.332 | 207.939 | 241.632 |
| post_callback_before_preview | 11 | 0.316 | 0.336 | 0.726 | 0.930 |
| preview | 11 | 275.505 | 299.821 | 317.560 | 319.406 |
| post_preview_analysis_tail | 11 | 0.372 | 0.396 | 0.439 | 0.591 |
| post_analysis_identity_crc_gate | 11 | 1.051 | 1.069 | 1.126 | 1.663 |
| before_job_receipt | 11 | 0.006 | 0.006 | 0.007 | 0.008 |
| job_receipt_write | 11 | 0.068 | 0.073 | 0.080 | 0.091 |
| formal_summary_put | 11 | 0.143 | 0.156 | 0.180 | 0.286 |
| formal_analysis_receipt_put | 11 | 0.034 | 0.036 | 0.040 | 0.045 |
| validated_service | 11 | 427.632 | 465.240 | 510.718 | 541.782 |

summary／receipt put是analysis tail的子項；MATLAB stages是callback的子項。不可將父子階段重複加總。P90使用排序後(n−1)×0.9線性插值。

Process wall **15.587126s**；整批從輸入驗證前至process結束及outer events保存 **15.617398s**，未含最後BATCH_RESULT寫檔。
啟動至driver ready觀測區間 4.662124–4.667222s；Java量得decoder初始化 **0.386016s**，包含兩份public語意比對。
最後ACK至process exit觀測 **4.027141s**；此為ACK polling／worker收尾／runtime結束／Python wait的合計，純shutdown為N/A。

| Host服務速率分母 | Serviced bytes | kbps |
|---|---:|---:|
| 整批batch時間 | 27831 | 14.256 |
| 同process首job analysis開始至末receipt保存 | 27831 | 34.277 |
| 後續jobs analysis開始至末receipt保存 | 25207 | 39.264 |
| 後續MATLAB job active時間總和 | 25207 | 128.200 |

以上均為重播工作之Host服務速率，非唯一媒體goodput、RF吞吐或即時串流資格。

L0／L1歷史比較只使用相同保存raw；舊冷啟process為先前實驗，沒有本輪重新成對cold測量。舊process排除正式Python preview／receipt，不能直接與新formal service相除宣稱加速。

| Source | New n | Prior cold process s | Prior cold packet ms | New CE/EQ/PTRS median ms | New formal service median ms |
|---|---:|---:|---:|---:|---:|
| L0 | 2 | 9.202352 | 709.883 | 86.601 | 472.574 |
| L1 | 3 | 9.099027 | 691.958 | 85.264 | 448.262 |

首次播放、buffer occupancy／underflow、stall、A/V sync、continuous playback duration及真正live application goodput均N/A。
