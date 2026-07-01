% clear, clc; % 保持註解狀態，配合自動化腳本
script_dir = fileparts(mfilename('fullpath'));
matlab_root = fileparts(script_dir);

% This function will have to point to the transmitter samples to validate the data
DEC = CONFIG_5G_DECODER(fullfile(matlab_root, 'TX_data', 'QPSK', 'N_RE_145_RATE_490', 'slotFR2_CH1_NRE145'));

% [修正 1] 修正資料夾路徑，對齊 loopback_test 的儲存位置
folder = fullfile(matlab_root, 'RX_data', 'SPLIT6');
plot_folder = fullfile(matlab_root, '..', 'results', 'split6_matlab_decoder');
if ~exist(plot_folder, 'dir')
    mkdir(plot_folder);
end

packet_files = dir(fullfile(folder, 'Packet_*.bin'));
frame_num = numel(packet_files);
save_data = false;
SIGNAL.FR = 2;
SIGNAL.SCS = 240;
SIGNAL.PLOT_RESULTS = false;
%%
wrong_bits=zeros(frame_num,1);
snr=zeros(frame_num,1);
bad_pkts_ind=zeros(frame_num,1);
packet_not_detected=0;

for frame_idx= 0:frame_num-1
   fn=[folder '/Packet_' num2str(frame_idx)];

   try
      f=fopen([fn '.bin']);
      XX=double(fread(f,'*uint16'));
      fclose(f);
   catch
      disp(['[警告] 找不到封包: ' fn '.bin']);
      packet_not_detected=packet_not_detected+1;
      continue
   end

   % FPGA 已經解碼完畢，直接將二進位資料轉回 Bits
   bits = int2bit(XX,16,false);
   packetLength = DEC.nInfoBits * DEC.nCodewords; 
   info = nrDLSCHInfo(DEC.trBlkSizes,DEC.decodeDLSCH.TargetCodeRate);
   decoded = reshape(bits,info.K,info.C);
   desegmented = nrCodeBlockDesegmentLDPC(decoded,info.BGN,DEC.trBlkSizes+info.L);
   [decbits,blkErr] = nrCRCDecode(desegmented,info.CRC);

   wrong_bits(frame_idx+1)=sum(DEC.trBlk ~= decbits);
   disp(['Packet ' num2str(frame_idx) ' 誤碼率 (BER) = ' num2str(sum(DEC.trBlk ~= decbits)) '/' num2str(length(decbits))]);

   if wrong_bits(frame_idx+1) > 0
      bad_pkts_ind(frame_idx+1)=1;
   end
end

decoded_frame_num = frame_num - packet_not_detected;

% [修正 2] 加上 try-catch 保護，防止 loopback 沒產生 SNR 檔案導致當機
fn=[folder '/SNR_values' ];
try
    f=fopen([fn '.bin']);
    if f ~= -1
        XX=double(fread(f,'*double'));
        fclose(f);
        pssEnergy = fi(0,1,25,11);
        pssEnergy.int = XX(1:decoded_frame_num)*power(2,16);
        noiseEst = fi(0,1,32,31);
        noiseEst.int = XX(decoded_frame_num+1:end)*power(2,31);
        power_ratio=((double(pssEnergy)/256) - (double(noiseEst)/2048) ) ./ ((double(noiseEst)/2048));
        snr=pow2db(power_ratio(power_ratio> 0));
        mean_snr= trimmean(double(snr),20);
        disp(['平均 SNR = ' num2str(mean_snr) ' dB']);
    else
        error('Invalid file');
    end
catch
    disp('[提示] 找不到 SNR_values.bin (Loopback 模式下正常，略過 SNR 計算)');
    mean_snr = 0;
end

% 輸出最終結果
total_bits=length(DEC.trBlk)*(decoded_frame_num);
disp('-----------------------------------');
disp(['總結: 成功接收並解碼 ' num2str(decoded_frame_num) ' 個封包']);
if decoded_frame_num > 0
    disp(['總體誤碼率 (Total BER) = ' num2str(sum(wrong_bits(:))) '/' num2str(total_bits)]);
    if sum(wrong_bits(:)) == 0
        disp('🎉 解碼大成功！資料完全無誤！');
    end
end

summary_file = fullfile(plot_folder, 'BER_summary.txt');
f = fopen(summary_file, 'w');
fprintf(f, 'SPLIT6 MATLAB decoder summary\n');
fprintf(f, 'Packets decoded: %d\n', decoded_frame_num);
for frame_idx = 0:frame_num-1
    fprintf(f, 'Packet %d BER = %d/%d\n', frame_idx, wrong_bits(frame_idx+1), length(DEC.trBlk));
end
fprintf(f, 'Total BER = %d/%d\n', sum(wrong_bits), total_bits);
fclose(f);
disp(['Saved decoder outputs to: ' plot_folder]);

if save_data
   save([folder '/BER.mat'],"total_bits","bad_pkts_ind","snr","wrong_bits","mean_snr");
end
