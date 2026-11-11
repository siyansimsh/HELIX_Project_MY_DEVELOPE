from pathlib import Path
import difflib,json,hashlib,subprocess
T=Path(__file__).resolve().parents[1];R=T.parents[1]; H=T/'host'
p=R/'include/radio_control.h';s=p.read_text();anchor='        uint32_t read_register(uint32_t address);'
assert s.count(anchor)==1
s=s.replace(anchor,anchor+'''
        // Isolated P3 only; no generic write endpoint or DSA/reset access.
        void p3_write_arm(uint32_t value) {
            if(value!=0 && value!=0x50330001u) throw std::runtime_error("P3_INVALID_ARM_KEY");
            cmdManager->writeReg(0xB000C008u,value);
        }
''').replace('#include <cstdint>','#include <cstdint>\n#include <stdexcept>')
(H/'radio_control_p3.h').write_text(s)
(H/'radio_control.patch').write_text(''.join(difflib.unified_diff(p.read_text().splitlines(True),s.splitlines(True),fromfile=str(p),tofile=str(H/'radio_control_p3.h'))))
