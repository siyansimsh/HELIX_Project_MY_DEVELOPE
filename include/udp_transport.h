#ifndef HELIX_UDP_TRANSPORT_H
#define HELIX_UDP_TRANSPORT_H

#include <cstdint>
#include <netinet/ip.h>
#include <string>
#include <sys/types.h>
#include <vector>

/**
 * @brief Maximum payload size for UDP packets.  This value should be chosen carefully
 *        considering MTU (Maximum Transmission Unit) to avoid IP fragmentation.
 */
#define MAX_PAYLOAD_SIZE 8192

/**
 * @brief Uncomment to enable UDP debug messages using perror.  This will print error
 *        messages to stderr when UDP operations fail.  Define it in your build system or
 *        directly here for debugging purposes.
 */
//#define UDP_DEBUG_MODE

#ifdef UDP_DEBUG_MODE
#define DEBUG_PRINT(x) perror(x)
#else
#define DEBUG_PRINT(x)    // Nothing
#endif

namespace helix {

    enum class udp_receive_status {
        not_started,
        complete,
        timeout_no_data,
        timeout_partial,
        socket_error,
        unexpected_source,
        unexpected_datagram_size,
        truncated,
        queue_overflow,
        desynchronized
    };

    const char* udp_receive_status_name(udp_receive_status status);

    struct udp_datagram_record {
        size_t index = 0;
        size_t expected_bytes = 0;
        ssize_t wire_bytes = 0;
        size_t copied_bytes = 0;
        size_t cumulative_offset = 0;
        int64_t monotonic_timestamp_ns = 0;
        std::string source_ip;
        uint16_t source_port = 0;
        bool truncated = false;
        bool overflow_counter_present = false;
        uint32_t rxq_overflow = 0;
    };

    struct udp_receive_report {
        udp_receive_status status = udp_receive_status::not_started;
        std::string error;
        size_t expected_bytes = 0;
        size_t received_bytes = 0;
        size_t mss = 0;
        std::vector<size_t> expected_datagram_lengths;
        std::vector<udp_datagram_record> datagrams;
        bool desynchronized = false;
        int error_number = 0;
        int socket_receive_buffer_bytes = 0;
        bool socket_overflow_reporting_enabled = false;
        uint32_t overflow_start = 0;
        uint32_t overflow_end = 0;
    };

    /** @brief Summary of datagrams removed by a nonblocking stale-queue drain. */
    struct udp_drain_report {
        uint64_t datagrams = 0;
        uint64_t bytes = 0;
    };

    /**
     * @class udp_socket
     * @brief A class for managing a UDP socket connection.  Provides functionality for
     *        sending and receiving data over UDP.
     */
    class udp_socket {

    public:
        /**
         * @brief Sends data over the UDP socket.  Handles fragmentation if the data exceeds MAX_PAYLOAD_SIZE.
         *
         * @param data      A pointer to the data to send.
         * @param num_bytes The number of bytes to send.
         */
        bool send(void *data, ssize_t num_bytes);

        /**
         * @brief Receives data over the UDP socket.  This function expects the complete message to be sent in a single or multiple packets.
         *
         * @param data      A pointer to the buffer to store the received data.
         * @param num_bytes The maximum number of bytes to receive.
         * @return          The number of bytes actually received, or -1 on error.
         */
        ssize_t recv(void *data, ssize_t num_bytes);

        /**
         * @brief Receives one logical payload as an exact sequence of UDP datagrams.
         *
         * recvmsg(MSG_TRUNC) is used so a truncated datagram cannot be mistaken for a
         * valid fragment.  A partial timeout or any fragment-shape violation marks
         * the socket desynchronized; subsequent calls fail closed.
         */
        udp_receive_report recv_exact_datagrams(
            void *data,
            size_t num_bytes,
            size_t mss = MAX_PAYLOAD_SIZE);

        void set_receive_mss(size_t mss);
        size_t receive_mss() const;
        bool receive_desynchronized() const;
        const udp_receive_report& last_receive_report() const;
        uint16_t local_port() const;

        /**
         * @brief Removes every datagram already queued on this socket without
         *        waiting for new traffic.
         *
         * The caller must treat a non-zero report as stale cross-run input;
         * draining makes the socket clean but does not make that run valid.
         */
        udp_drain_report drain_pending_datagrams();

        /**
         * @brief Constructor for the udp_socket class.  Creates and binds a UDP socket.
         *
         * @param _ip         The IP address of the server to connect to (e.g., "127.0.0.1").
         * @param client_port The port number to use for the client socket. This is the port the FPGA PHY testbed will send data to.
         */
        udp_socket(
            const char *_ip,
            int client_port,
            int server_port = -1,
            int receive_timeout_us = 200000);
        ~udp_socket();

        udp_socket(const udp_socket&) = delete;
        udp_socket& operator=(const udp_socket&) = delete;

    private:
        /** @brief The socket file descriptor. */
        int socket_;
        /** @brief The client address structure. */
        sockaddr_in clientAddr;
        /** @brief The server address structure. */
        sockaddr_in serverAddr;
        /** @brief The IP address of the server as a string. */
        std::string ip;
        size_t receive_mss_;
        bool receive_desynchronized_;
        bool overflow_reporting_enabled_;
        uint32_t last_rxq_overflow_;
        udp_receive_report last_receive_report_;
    };

    /**
     * @class udp_transport
     * @brief A class to manage multiple UDP sockets for different types of data (data, control, metadata).
     */
    class udp_transport {
    public:
        /**
         * @brief Constructor for the udp_transport class.  Creates three UDP sockets for data, control, and metadata.
         *
         * @param _ip            The IP address of the server to connect to (e.g., "127.0.0.1").
         * @param data_port     The port number to use for the data socket.
         * @param control_port  The port number to use for the control socket.
         * @param metadata_port The port number to use for the metadata socket.
         */
        udp_transport(const char *_ip, int data_port, int control_port, int metadata_port)
                : data_socket(_ip, data_port), control_socket(_ip, control_port), metadata_socket(_ip, metadata_port) {}

        /** @brief UDP socket for transmitting and receiving data. */
        udp_socket data_socket;
        /** @brief UDP socket for sending and receiving control commands. */
        udp_socket control_socket;
        /** @brief UDP socket for sending and receiving metadata. */
        udp_socket metadata_socket;
    };

}

#endif //HELIX_UDP_TRANSPORT_H
