`timescale 1ns/1ps
`default_nettype none

// Both inputs are asynchronous stop requests. The existing PFS1 watchdog
// retains the request and asserts the runtime fences without a clock edge.
module helix_fpd_atb_fault(
    input wire fpd_atb_irq,
    input wire local_owner_fault,
    output wire pfs_owner_fault
);
    assign pfs_owner_fault = fpd_atb_irq | local_owner_fault;
endmodule

`default_nettype wire
