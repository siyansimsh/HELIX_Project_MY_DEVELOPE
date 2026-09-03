# Xilinx installer runaway-log containment receipt

Status: `CONTAINED_NO_ACTIVE_WRITER_FOUND`

Inspection window: 2026-09-03 17:03–17:44 Asia/Taipei  
Inspection type: host/process read-only checks; no file deletion or truncation

## Target

- Path: `/home/lab609/.Xilinx/xinstall/xinstall-2026-09-02_22-07-35.log`
- Size: `628748514834` bytes (about 585.57 GiB)
- Allocated 512-byte blocks: `1228024584`
- Owner/mode: `lab609:lab609`, `0664`
- Final observed mtime/ctime: `2026-09-03 04:16:19.054832732 +0800`
- Filesystem at 17:44: `990153977856 / 4030803197952` bytes used; `2835819073536` bytes available (26% used)

Repeated size checks during the inspection window returned the same byte count
and timestamp. Escalated `lsof -- <path>` and `fuser -v <path>` found no open
file descriptor or owning PID. There was therefore no live process to signal;
no `kill` was issued.

The exact historical PID, executable and argv cannot be recovered after process
exit because process accounting is unavailable (`lastcomm` is not installed).
The log contents identify the probable producer as the Xilinx 2022.2 installer
CLI extracted under `/tmp/xilinx_2022_2_clean_install_probe/`, but this is an
inference, not an exact process receipt.

## Preserved head signature

```text
2026-09-02 22:07:36,039 DEBUG: com.xilinx.installer.data.IDataManager:-1 - Checking to see if Serialized IDATA_LOCATION_FROM_USER is set.
2026-09-02 22:07:36,040 DEBUG: com.xilinx.installer.data.IDataManager:-1 - Serialized idata file found, /tmp/xilinx_2022_2_clean_install_probe/data/idata.ser.z
2026-09-02 22:07:36,304 DEBUG: com.xilinx.installer.data.IDataManager:-1 - deserialized file: /tmp/xilinx_2022_2_clean_install_probe/data/idata.ser.z in 0 min, 0 sec
```

## Preserved tail signature

The final lines repeat this error at very high rate with timestamps ending at
`2026-09-03 04:16:19.056`:

```text
ERROR: com.xilinx.installer.cli.f:-1 - Not a valid choice. Please enter a number corresponding to the product you would like to install.
```

## Disposition

- Writer containment: complete; no active writer was present when inspected.
- Source installation directories: untouched.
- Log: preserved byte-for-byte at its original path; not hashed because reading
  the full 585.57 GiB solely for a digest would impose avoidable I/O load.
- Deletion/truncation: not performed and remains a separate explicit-approval
  decision.
- If the file size or mtime changes again, treat this receipt as invalid and
  repeat PID/open-file capture before signaling the exact writer.
