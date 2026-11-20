"""Derive the two existing packaged Verilog files for the split-MAC UDP candidate."""
from pathlib import Path


def _replace(text: str, old: str, new: str, occurrences: int = 1) -> str:
    if text.count(old) != occurrences:
        raise ValueError(f'UDP source changed at {old!r}')
    return text.replace(old, new)


def coherent_address_sources(top: str, csr: str) -> tuple[str, str]:
    """Keep the external IP ports and file sets used by IP Integrator."""
    wires = 'wire [31:0] ip,gw,sm,ifg,mss;'
    top = _replace(top, wires, wires + '\nwire ip_space, gateway_space, ip_write, gateway_write;')
    top = _replace(top, '.local_ip(ip),', '''.local_ip(ip),
        .ip_space(ip_space), .gateway_space(gateway_space),
        .ip_write(ip_write), .gateway_write(gateway_write),''')
    for number in (0, 1):
        loop = f'index < 32; index=index+1)\n    begin: vt_single_sync_{number}\n'
        top = _replace(top, loop, loop.replace('index < 32', 'index < (ISAC_RAW_MODE == 2 ? 0 : 32)'))
    top = _replace(top, 'genvar index;', '''generate
    if (ISAC_RAW_MODE == 2) begin : coherent_address
        isac_udp_address_word_cdc ip_transfer (
            .src_clk(s00_axi_aclk), .src_resetn(s00_axi_aresetn),
            .src_word(ip), .src_write(ip_write), .src_space(ip_space),
            .dst_clk(clk), .dst_word(local_ip)
        );
        isac_udp_address_word_cdc gateway_transfer (
            .src_clk(s00_axi_aclk), .src_resetn(s00_axi_aresetn),
            .src_word(gw), .src_write(gateway_write), .src_space(gateway_space),
            .dst_clk(clk), .dst_word(gateway_ip)
        );
    end else begin : legacy_address_admission
        assign ip_space = 1'b1;
        assign gateway_space = 1'b1;
    end
endgenerate

genvar index;''')
    module = Path(__file__).with_name('rtl') / 'isac_udp_address_word_cdc.v'
    top += '\n' + module.read_text()

    ports = 'output wire [C_S_AXI_DATA_WIDTH-1 : 0] local_ip,'
    csr = _replace(csr, ports, '''input wire ip_space, gateway_space,
        output wire ip_write, gateway_write,
        ''' + ports)
    csr = _replace(csr, '// I/O Connections assignments', '''wire [1:0] incoming_word = S_AXI_AWADDR[ADDR_LSB+OPT_MEM_ADDR_BITS:ADDR_LSB];
    wire [1:0] accepted_word = axi_awaddr[ADDR_LSB+OPT_MEM_ADDR_BITS:ADDR_LSB];
    wire has_bytes = |S_AXI_WSTRB;
    wire address_admissible = !has_bytes || ((incoming_word != 0 || ip_space) &&
                                             (incoming_word != 1 || gateway_space));
    wire admit_write = S_AXI_AWVALID && S_AXI_WVALID && aw_en && address_admissible;
    assign ip_write = slv_reg_wren && has_bytes && accepted_word == 0;
    assign gateway_write = slv_reg_wren && has_bytes && accepted_word == 1;

    // I/O Connections assignments''')
    csr = _replace(csr, 'S_AXI_AWVALID && S_AXI_WVALID && aw_en)', 'admit_write)', 2)
    csr = _replace(csr, 'S_AXI_WVALID && S_AXI_AWVALID && aw_en )', 'admit_write)')
    return top, csr
