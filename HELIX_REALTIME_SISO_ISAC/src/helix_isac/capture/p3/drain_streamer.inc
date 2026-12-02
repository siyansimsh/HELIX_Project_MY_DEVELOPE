        // P3PD only. Arm both PL directions before uploading the single replay grid.
        bool prepare_burst_drain(size_t bytes, unsigned copies, uint32_t& reply) {
            if (!triggerTX(bytes))
                return false;
            reply = cmdManager->sendCmd({"drain ", {std::to_string(copies)}}, true);
            return true;
        }

        bool upload_prepared_grid(void* data, size_t bytes) {
            return udp->data_socket.send(data, bytes);
        }

        udp_receive_report collect_drain_grid(std::vector<uint8_t>& bytes) {
            return udp->data_socket.recv_exact_datagrams(bytes.data(), bytes.size(), data_receive_mss());
        }

        bool receive_drain_status(uint32_t& status) {
            uint8_t word[4];
            if (udp->control_socket.recv(word, sizeof(word)) != sizeof(word))
                return false;
            status = uint32_t(word[0]) | (uint32_t(word[1]) << 8) |
                     (uint32_t(word[2]) << 16) | (uint32_t(word[3]) << 24);
            return true;
        }
