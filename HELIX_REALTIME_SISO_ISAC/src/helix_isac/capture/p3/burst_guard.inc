 // One reservation, one upload and no priming. Low nibbles alone alias at N=16.
 void reserve_burst(unsigned commits, unsigned copies) {
    if(stopped_ || !armed || pending || done+copies>max_tx_) fail("P3P_BURST_RESERVATION");
    const auto idle=0x10000u | ((commits&15u)<<12) | (done&15u)*0x111u;
    if((status("BEFORE_BURST")&0x3ffff)!=idle) fail("P3_NOT_IDLE_AT_EXPECTED_EPOCH");
    pending=true;
 }
 void finish_burst(unsigned copies, uint32_t baseline, unsigned prior_commits) {
    if(!armed || !pending || done!=baseline || copies<2 || copies>max_tx_) fail("P3P_BURST_RESERVATION");
    const uint32_t nibble=(baseline+copies)&15;
    poll("P3P_BURST_COMPLETE",[&](uint32_t v){
        const uint32_t delta=read(0xB000C014)-baseline;
        if(delta>copies) fail("P3P_DONE32_OVERSHOOT");
        return delta==copies && (v&0x3ffff)==(0x10000u|(((prior_commits+1)&15u)<<12)|nibble*0x111u);
    });
    done=baseline+copies;
    pending=false;
 }
