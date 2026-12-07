//============================================================================
// EE 224 Course Project - Part A
// pe.v : MAC Processing Element (PE) for an output-stationary systolic array
//
//   aout(t) = ain(t-1)
//   bout(t) = bin(t-1)
//   cout(t) = cout(t-1) + ain(t-1) * bin(t-1)
//
// All three outputs are registered (the "REG" boxes in the block diagram).
// On every rising clock edge the values of ain/bin present just before the
// edge are latched into aout/bout and their product is added into cout.
// ain/bin are signed two's-complement W-bit numbers; cout is an A-bit
// signed accumulator. reset is synchronous and active-high and clears all
// three registers (used to start a fresh matrix product).
//============================================================================
`timescale 1ns/1ps
module pe #(
    parameter W = 8,                         // data width of a and b
    parameter A = 32                         // accumulator width of c
)(
    input  wire                 clk,
    input  wire                 reset,       // synchronous, active-high
    input  wire signed [W-1:0]  ain,         // operand from the left neighbour
    input  wire signed [W-1:0]  bin,         // operand from the top neighbour
    output reg  signed [W-1:0]  aout,        // ain delayed by one clock -> right
    output reg  signed [W-1:0]  bout,        // bin delayed by one clock -> down
    output reg  signed [A-1:0]  cout         // running sum of ain*bin
);

    // Full-precision signed product, sign-extended to the accumulator width
    wire signed [2*W-1:0] prod = ain * bin;

    always @(posedge clk) begin
        if (reset) begin
            aout <= {W{1'b0}};
            bout <= {W{1'b0}};
            cout <= {A{1'b0}};
        end else begin
            aout <= ain;                     // aout(t) = ain(t-1)
            bout <= bin;                     // bout(t) = bin(t-1)
            cout <= cout + prod;             // cout(t) = cout(t-1) + ain(t-1)*bin(t-1)
        end
    end

endmodule
