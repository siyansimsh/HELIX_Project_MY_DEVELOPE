#include "../include/helix.h"
#include "../include/defines.h"
#include <iostream>
#include <cstdlib>
#include <unistd.h>
#include <stdexcept>
#include <string>

namespace helix {
    helix::helix(const char* _ip):
            ip(_ip)
    {
        udp= new udp_transport(ip,UDP_DATA_PORT,UDP_CONTROL_PORT,UDP_METADATA_PORT);
        cmd = new cmd_manager(udp);
        stream = new streamer(udp, cmd);
        control= new radio_control(cmd, stream);

        //This command will reset the TX and RX blocks
        bool platform_ready = false;
        std::string last_error;
        for (int attempt = 0; attempt < 5; ++attempt) {
            try {
                if (control->init_platform()) {
                    platform_ready = true;
                    break;
                }
            } catch (const std::exception& ex) {
                last_error = ex.what();
            }
            usleep(100000);
        }

        if(!platform_ready){
            throw std::runtime_error(
                "Platform is not available" +
                (last_error.empty() ? std::string() : ": " + last_error));
        }


    }


} // helix
