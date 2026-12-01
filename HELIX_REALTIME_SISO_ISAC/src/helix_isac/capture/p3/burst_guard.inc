 // One reservation, one upload and no priming. Low nibbles alone alias at N=16.
 void finish_burst(unsigned copies, uint32_t baseline) {
    if(!armed || !pending || done || copies<2 || copies>max_tx_) fail("P3P_BURST_RESERVATION");
    const uint32_t nibble=copies&15;
    poll("P3P_BURST_COMPLETE",[&](uint32_t v){
        const uint32_t delta=read(0xB000C014)-baseline;
        if(delta>copies) fail("P3P_DONE32_OVERSHOOT");
        return delta==copies && (v&0x3ffff)==(0x11000u|nibble*0x111u);
    });
    done=copies;
    pending=false;
 }
