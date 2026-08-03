cmake_minimum_required(VERSION 3.0)
project(HELIX)

set(CMAKE_CXX_STANDARD 17)
include(CTest)

add_library(HELIX
        lib/udp_transport.cpp
        include/udp_transport.h
        lib/cmd_manager.cpp
        include/cmd_manager.h
        lib/streamer.cpp
        include/streamer.h
        lib/radio_control.cpp
        include/radio_control.h
        lib/helix.cpp
        include/helix.h
        include/defines.h
        lib/dpdk.cpp
        include/ldpc_configuration.h
        lib/ldpc_configuration.cpp
)

add_executable(throughput_experiments_tx examples/throughput_experiment_tx.cpp
        examples/helpers.cpp
        examples/helpers.h)

add_executable(throughput_experiments_rx examples/throughput_experiment_rx.cpp
        examples/helpers.cpp
        examples/helpers.h)

add_executable(microbenchmark examples/microbenchmark_exp.cpp
        examples/helpers.cpp
        examples/helpers.h)

target_link_libraries(microbenchmark
        HELIX)

target_link_libraries(throughput_experiments_tx
        HELIX)

target_link_libraries(throughput_experiments_rx
        HELIX)


add_executable(latency_node_a examples/measure_latency_tx.cpp
        examples/helpers.cpp
        examples/helpers.h)

add_executable(latency_node_b examples/measure_latency_rx.cpp
        examples/helpers.cpp
        examples/helpers.h)

target_link_libraries(latency_node_a
        HELIX)

target_link_libraries(latency_node_b
        HELIX)

add_executable(loopback examples/loopback_test.cpp
        examples/helpers.cpp
        examples/helpers.h
)
target_link_libraries(loopback
        HELIX)

add_executable(directrf_OTA_loopback_test
        examples/directrf_OTA_loopback_test.cpp
        examples/helpers.cpp
        examples/helpers.h
)
target_link_libraries(directrf_OTA_loopback_test
        HELIX)

add_executable(hw_accel_exp examples/hw_accel.cpp        examples/helpers.cpp
        examples/helpers.h
)

target_link_libraries(hw_accel_exp
        HELIX)

add_executable(experiment_runner experiments/experiment_runner.cpp
        examples/helpers.cpp
        examples/helpers.h
)

target_link_libraries(experiment_runner
        HELIX)

if(BUILD_TESTING)
    find_package(Threads REQUIRED)
    find_package(Python3 COMPONENTS Interpreter REQUIRED)
    add_executable(udp_transport_tests
            tests/udp_transport_tests.cpp)
    target_link_libraries(udp_transport_tests
            HELIX
            Threads::Threads)
    add_test(NAME udp_transport_tests COMMAND udp_transport_tests)
    add_test(
            NAME experiment_runner_bw_low_profile_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/experiment_runner_bw_low_profile_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/waveform_profiles/4p95_qpsk_n145_r490_bw_low_tx7_2x_rx6.json
                    ${CMAKE_SOURCE_DIR}/experiments/waveform_profiles/4p95_qpsk_n145_r490_bw_low_tx7_2x_rx8_diag.json)
    add_test(
            NAME experiment_runner_5p25_bw_low_profile_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/experiment_runner_5p25_bw_low_profile_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/waveform_profiles/5p25_qpsk_n145_r490_bw_low_tx7_2x_rx6.json)
    add_test(
            NAME experiment_runner_5p25_bw_high_profile_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/experiment_runner_5p25_bw_high_profile_tests.py
                    $<TARGET_FILE:experiment_runner>)
    add_test(
            NAME experiment_runner_direct_loopback_order_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/experiment_runner_direct_loopback_order_tests.py
                    $<TARGET_FILE:experiment_runner>)
    add_test(
            NAME experiment_runner_2p4_bw_low_profile_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/experiment_runner_2p4_bw_low_profile_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/waveform_profiles/2p4_qpsk_n145_r490_bw_low_tx7_2x_rx6.json)
    add_test(
            NAME operator_campaign_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260729/E01_2p4_qpsk490_rx6_ota_rearm.sh
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_e02_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_e02_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260729/E02_2p4_qpsk490_rx6_ota_startup_discard.sh
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_e03_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_e03_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260729/E03_2p4_qpsk490_rx7_2x_ota_grid_control.sh
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_e03r1_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_e03r1_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260729/E03R1_2p4_qpsk490_rx7_2x_ota_grid_exact_repeat.sh
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_e04_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_e04_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260729/E04_2p4_qpsk490_rx7_2x_ota_two_startup_rearm0.sh
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_5p25_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_5p25_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260729/F01_5p25_bw_low_qpsk490_tx7_2x_rx6.sh
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_f01c_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_f01c_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260730/F01C_5p25_bw_low_rfdc2pass100ms_rx6.sh
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_f01d_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_f01d_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260730/F01D_2p4_bw_low_path_discriminator_rx6.sh
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_f01e_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_f01e_tests.py)
    add_test(
            NAME operator_campaign_f01f_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_f01f_tests.py)
    add_test(
            NAME operator_campaign_f01g_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_f01g_tests.py)
    add_test(
            NAME operator_campaign_f01h_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_f01h_tests.py)
    add_test(
            NAME operator_campaign_f02_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_f02_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260730/F02_5p25_bw_high_qpsk490_tx7_2x_rx6.sh
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_f02t_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_f02t_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260730/F02T_5p25_bw_high_qpsk490_tx7_2x_rx6_direct_order.sh
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_g01_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_g01_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260731/G01_2p4_bw_high_qpsk490_tx7_2x_rx6_direct_order.sh
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_g02_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_g02_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260731/G02_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_grid_visibility_direct_order.sh
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_g03_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_g03_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260731/G03_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_conducted_alternate_rx_port_direct_order.sh
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_g04_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_g04_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260731/G04_5p25_bw_high_qpsk490_tx7_2x_rx7_2x_ota_portproven_direct_order.sh
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_g05_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_g05_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260731/G05_5p25_ota_qpsk490_split_discovery.sh
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_g06_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_g06_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260731/G06_5p25_ota_rx8_raw_energy_visibility.sh
                    ${CMAKE_SOURCE_DIR}/scripts/analyze_rx8_visibility.py
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_g07_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_g07_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260731/G07_5p25_conducted_rx8_raw_energy_control.sh
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_g08_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_g08_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260731/G08_5p25_ota_rx8_orientation_control.sh
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_g09_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_g09_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260731/G09_5p25_ota_rx8_host_wifi_off_control.sh
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_g10_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_g10_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260731/G10_5p25_plus3db_conducted_rx8_linearity_headroom_control.sh
                    ${CMAKE_SOURCE_DIR})
    add_test(
            NAME operator_campaign_g11_tests
            COMMAND ${Python3_EXECUTABLE}
                    ${CMAKE_SOURCE_DIR}/tests/operator_campaign_g11_tests.py
                    $<TARGET_FILE:experiment_runner>
                    ${CMAKE_SOURCE_DIR}/experiments/campaigns/20260731/G11_5p25_conducted_rx7_2x_direct_order_prearm_discriminator.sh
                    ${CMAKE_SOURCE_DIR})
endif()
