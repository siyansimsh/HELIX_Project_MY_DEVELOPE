"""Pinned original command grammar/handlers and missing DMA length contract."""
from ..storage import REPO,atomic_json,atomic_bytes,descriptor,checked

REFERENCE_NAMES=(
 'arm_baremetal_app/cmd_parser.c','arm_baremetal_app/cmd_parser.h',
 'arm_baremetal_app/tools.h','arm_baremetal_app/gpio_driver.h',
 'arm_baremetal_app/udp_driver.c','arm_baremetal_app/udp_dma_driver.c',
 'arm_baremetal_app/udp_dma_driver.h','arm_baremetal_app/rx_driver.c',
 'arm_baremetal_app/tx_driver.c','arm_baremetal_app/rfdc_driver.c',
 'lib/cmd_manager.cpp','lib/streamer.cpp')

def archive_reference(root):
    rows=[]
    for name in REFERENCE_NAMES:
        origin=descriptor(REPO/name);target=root/'reference_archive'/name
        atomic_bytes(target,checked(origin).read_bytes());rows.append(dict(original=origin,archive=descriptor(target)))
    atomic_json(root/'ASCII_REFERENCE.json',dict(files=rows,actual_firmware_or_dma_integrated=False))
    return rows
