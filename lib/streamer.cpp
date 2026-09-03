#include "../include/streamer.h"
#include "../include/defines.h"
#include "cmath"
#include <cstring>
#include <unistd.h>
#include <chrono>

namespace helix {
    namespace {
        constexpr ssize_t kMetadataAxisBeatBytes = 8;
        constexpr ssize_t kMetadataEnergyBytes = 2 * kMetadataAxisBeatBytes;
        constexpr ssize_t kMetadataCfoBytes = kMetadataAxisBeatBytes;
        constexpr ssize_t kMetadataTerminalBytes = kMetadataAxisBeatBytes;

        int32_t read_le_i32(const uint8_t* data) {
            const uint32_t value = static_cast<uint32_t>(data[0]) |
                                   (static_cast<uint32_t>(data[1]) << 8U) |
                                   (static_cast<uint32_t>(data[2]) << 16U) |
                                   (static_cast<uint32_t>(data[3]) << 24U);
            return static_cast<int32_t>(value);
        }
    }

    bool streamer::unpack_metadata(slot_str* slot, bool ce_enable,
                                   bool energy_enable, bool cfo_enable,
                                   bool pre_ce_enable){
        ssize_t num_bytes=0;
        auto pre_ce_size = pre_ce_enable
            ? static_cast<ssize_t>(slot->pre_ce_grid.size()) : 0;
        auto ce_size=ce_enable ? (ssize_t)slot->channel_estimation.size() : 0;
        if (pre_ce_enable) num_bytes += pre_ce_size;
        if (ce_enable)num_bytes+=ce_size;
        if (energy_enable) num_bytes+=kMetadataEnergyBytes;
        if (cfo_enable) num_bytes+=kMetadataCfoBytes;

        if (!num_bytes) {
            slot->pre_ce_grid.clear();
            slot->channel_estimation.clear();
            return true;
        }

        // packetizer_RT emits complete 64-bit AXI beats.  CFO therefore
        // occupies one eight-byte beat even though only its low 32 bits carry
        // the signed value.  The packet is terminated by a further all-zero
        // eight-byte beat with TLAST asserted.
        num_bytes += kMetadataTerminalBytes;

        std::vector<uint8_t> buffer(static_cast<size_t>(num_bytes), 0);

        ssize_t recv_bytes=udp->metadata_socket.recv(buffer.data(),num_bytes);
        if(recv_bytes != num_bytes) {
            const auto& report = udp->metadata_socket.last_receive_report();
            STREAM_DEBUG_PRINT(
                "STREAMER_DEBUG: metadata receive failed: status=%s "
                "bytes=%zu/%zd datagrams=%zu\n",
                udp_receive_status_name(report.status),
                report.received_bytes,
                num_bytes,
                report.datagrams.size());
            slot->channel_estimation.clear();
            slot->pre_ce_grid.clear();
            slot->snr = 0;
            slot->cfo = 0;
            slot->signal_pow = 0;
            slot->noise_pow = 0;
            return false;
        }

        const uint8_t* data = buffer.data();

        if (pre_ce_enable){
            slot->pre_ce_grid.assign(data, data + pre_ce_size);
            data += pre_ce_size;
        } else {
            slot->pre_ce_grid.clear();
        }
        if (ce_enable){
            slot->channel_estimation.assign(data,data+ce_size);
            data+=ce_size;
        } else {
            slot->channel_estimation.clear();
        }
        if (energy_enable){
            const int32_t power = read_le_i32(data);
            const int32_t noise = read_le_i32(data + 8);
            slot->signal_pow=static_cast<double>(power)/pow(2,16);
            slot->noise_pow=static_cast<double>(noise)/pow(2,31);
            slot->snr=(slot->signal_pow-slot->noise_pow)/slot->noise_pow;
            data+=16;
        }
        if (cfo_enable){
            const int32_t cfo = read_le_i32(data);
            slot->cfo=round(240 * 1e3 * (cfo/pow(2,15)) / (2*M_PI));
            data+=kMetadataCfoBytes;
        }
        // The final AXI beat only carries TLAST and is intentionally ignored.
        return true;
    }

    bool streamer::triggerTX(ssize_t num_bytes){
        cmd_struct cmd_str;
        cmd_str.cmd="triggerTX ";
        cmd_str.cmdArgs.push_back(std::to_string(num_bytes));

        if(cmdManager->sendCmd(cmd_str,true)!=UDP_CMD_ACK){
            STREAM_DEBUG_PRINT("STREAMER_DEBUG: TX trigger wasn't set succesfully\n");
            return false;
        };
        return true;
    }

    bool streamer::triggerRX(ssize_t num_bytes, bool ce_enable,
                             bool energy_enable, bool cfo_enable,
                             int num_slots, bool pre_ce_enable){
        cmd_struct cmd_str;
        cmd_str.cmd="triggerRX ";
        cmd_str.cmdArgs.push_back(std::to_string(num_bytes));
        cmd_str.cmdArgs.push_back(std::to_string(ce_enable));
        cmd_str.cmdArgs.push_back(std::to_string(energy_enable));
        // The deployed firmware shifts this unsigned argument by bit 8.
        // Preserve bit 0 as CFO and use bit 1 as the new pre-CE flag, which
        // reaches packetizer R0 bit 9 without changing the command grammar.
        const unsigned cfo_and_pre_ce =
            (cfo_enable ? 1U : 0U) | (pre_ce_enable ? 2U : 0U);
        cmd_str.cmdArgs.push_back(std::to_string(cfo_and_pre_ce));
        cmd_str.cmdArgs.push_back(std::to_string(num_slots));

        if(cmdManager->sendCmd(cmd_str,true)!=UDP_CMD_ACK){
            STREAM_DEBUG_PRINT("STREAMER_DEBUG: RX trigger wasn't set succesfully\n");
            return false;
        };
        return true;
    }

    bool streamer::load_SSB_data(void *data, ssize_t num_bytes){
        cmd_struct cmd_str;
        cmd_str.cmd="loadSSB ";
        char reply[4];
        memset(reply,0,4);
        cmd_str.cmdArgs.push_back(std::to_string(num_bytes));

        cmdManager->sendCmd(cmd_str,false);
        for(int trial=0;trial<NUMBER_OF_RETRIES;trial++) {
            const ssize_t received = udp->control_socket.recv((void *) reply, sizeof(reply));
            if(received == static_cast<ssize_t>(sizeof(reply)) && reply[0]==UDP_CMD_ACK){
                return udp->control_socket.send(data,num_bytes);
            }
            usleep(50000);
        }
        STREAM_DEBUG_PRINT("STREAMER_DEBUG: Loading SSB block failed\n");
        return false;
    }


    bool streamer::transmit(void *data, ssize_t num_bytes){
        if(triggerTX(num_bytes)){
            return udp->data_socket.send(data,num_bytes);
        }
        return false;
    }
    bool streamer::transmit(const std::vector<std::vector<int16_t>>& data, ssize_t num_bytes_per_slot){
        ssize_t total_bytes=data.size()*num_bytes_per_slot;
        if(triggerTX(total_bytes)) {
            for (auto slot : data) {
                if (!udp->data_socket.send(slot.data(),num_bytes_per_slot)) {
                    return false;
                }
                usleep(1);
            }
            return true;
        }
        return false;
    }

    bool streamer::arm_receive(ssize_t num_bytes, bool ce_enable,
                                bool energy_enable, bool cfo_enable,
                                int num_slots, bool pre_ce_enable) {
        // A second arm must never leave an old transfer appearing valid to a
        // later collector.  Firmware accepts the newest triggerRX command.
        rx_receive_armed = false;
        if (!triggerRX(num_bytes, ce_enable, energy_enable, cfo_enable,
                       num_slots, pre_ce_enable)) {
            return false;
        }
        rx_receive_armed = true;
        return true;
    }

    bool streamer::collect_armed_receive(slot_str* slot, ssize_t num_bytes,
                                          bool ce_enable,
                                          bool energy_enable,
                                          bool cfo_enable,
                                          bool pre_ce_enable) {
        const size_t pre_ce_size =
            pre_ce_enable ? slot->pre_ce_grid.size() : 0;
        const size_t ce_size = ce_enable ? slot->channel_estimation.size() : 0;
        slot->data.assign(static_cast<size_t>(num_bytes), 0);
        slot->pre_ce_grid.assign(pre_ce_size, 0);
        slot->channel_estimation.assign(ce_size, 0);
        slot->snr = 0;
        slot->cfo = 0;
        slot->signal_pow = 0;
        slot->noise_pow = 0;
        slot->transport = udp_receive_report{};

        if (!rx_receive_armed) {
            STREAM_DEBUG_PRINT(
                "STREAMER_DEBUG: collect_armed_receive called without a successful arm\n");
            slot->data.clear();
            slot->pre_ce_grid.clear();
            slot->channel_estimation.clear();
            return false;
        }
        // Consume the local arm before blocking on the socket.  A failed or
        // desynchronized receive therefore cannot be collected again later.
        rx_receive_armed = false;

        slot->transport = udp->data_socket.recv_exact_datagrams(
            slot->data.data(),
            static_cast<size_t>(num_bytes),
            udp->data_socket.receive_mss());
        if(slot->transport.status != udp_receive_status::complete ||
           slot->transport.received_bytes != static_cast<size_t>(num_bytes)) {
            STREAM_DEBUG_PRINT(
                "STREAMER_DEBUG: data receive failed: status=%s bytes=%zu/%zd\n",
                udp_receive_status_name(slot->transport.status),
                slot->transport.received_bytes,
                num_bytes);
            slot->data.clear();
            slot->pre_ce_grid.clear();
            slot->channel_estimation.clear();
            return false;
        }
        slot->data.resize(slot->transport.received_bytes);
        if((ce_enable | energy_enable | cfo_enable | pre_ce_enable) & !slot->data.empty()){
            if (!unpack_metadata(slot, ce_enable, energy_enable, cfo_enable,
                                 pre_ce_enable)) {
                // The data-plane receive is independently complete at this
                // point.  Retain it so a metadata-plane failure cannot erase
                // the exact RX payload that MATLAB still needs to decode.
                slot->pre_ce_grid.clear();
                slot->channel_estimation.clear();
                return false;
            }
        }
        return true;
    }

    //void streamer::receive(slot_str* slot, ssize_t num_bytes, bool ce_enable, bool energy_enable, bool cfo_enable, std::chrono::time_point<std::chrono::high_resolution_clock>& stop ) {
    bool streamer::receive(slot_str* slot, ssize_t num_bytes, bool ce_enable,
                           bool energy_enable, bool cfo_enable,
                           bool pre_ce_enable) {
        if (!arm_receive(num_bytes, ce_enable, energy_enable, cfo_enable, 1,
                         pre_ce_enable)) {
            slot->data.clear();
            slot->pre_ce_grid.clear();
            slot->channel_estimation.clear();
            return false;
        }
        return collect_armed_receive(
            slot, num_bytes, ce_enable, energy_enable, cfo_enable,
            pre_ce_enable);
    }

    bool streamer::receive(std::vector<slot_str>* slot_burst, ssize_t num_bytes_per_slot, bool ce_enable, bool energy_enable, bool cfo_enable) {
        ssize_t total_bytes=slot_burst->size()*num_bytes_per_slot;

        if(triggerRX(total_bytes, ce_enable, energy_enable, cfo_enable,slot_burst->size())){
            for (auto& slot : *slot_burst){
                const size_t ce_size = ce_enable ? slot.channel_estimation.size() : 0;
                slot.data.assign(static_cast<size_t>(num_bytes_per_slot), 0);
                slot.channel_estimation.assign(ce_size, 0);
                slot.transport = udp->data_socket.recv_exact_datagrams(
                    slot.data.data(),
                    static_cast<size_t>(num_bytes_per_slot),
                    udp->data_socket.receive_mss());
                if(slot.transport.status != udp_receive_status::complete ||
                   slot.transport.received_bytes !=
                       static_cast<size_t>(num_bytes_per_slot)) {
                    STREAM_DEBUG_PRINT(
                        "STREAMER_DEBUG: data receive failed: status=%s bytes=%zu/%zd\n",
                        udp_receive_status_name(slot.transport.status),
                        slot.transport.received_bytes,
                        num_bytes_per_slot);
                    slot.data.clear();
                    slot.channel_estimation.clear();
                    return false;
                }
                slot.data.resize(slot.transport.received_bytes);
                if(ce_enable | energy_enable | cfo_enable){
                    if (!unpack_metadata(&slot, ce_enable, energy_enable, cfo_enable)) {
                        slot.data.clear();
                        slot.channel_estimation.clear();
                        return false;
                    }
                }
            }
            return true;
        }
        for (auto& slot : *slot_burst) {
            slot.data.clear();
            slot.channel_estimation.clear();
        }
        return false;
    }

} // helix
