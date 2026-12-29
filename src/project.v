/*
 * SPDX-License-Identifier: Apache-2.0
 *
 * PLACEHOLDER. This counter only proves that the build flow works
 * (8x4 tiles, 60 MHz, ihp-sg13cmos5l). Replace it with the engine.
 */
`default_nettype none

module tt_um_protocol_engine (
    input  wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,   // 1 = drive the pin, 0 = release it
    input  wire       ena,
    input  wire       clk,
    input  wire       rst_n
);
  reg [7:0] count;
  always @(posedge clk)
    if (!rst_n) count <= 8'd0;
    else        count <= count + 8'd1;

  assign uo_out  = count;
  assign uio_out = 8'd0;
  assign uio_oe  = 8'd0;

  wire _unused = &{ena, ui_in, uio_in, 1'b0};
endmodule
