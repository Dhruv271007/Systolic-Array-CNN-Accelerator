//============================================================================
// EE 224 Course Project - Part B
// systolic_array_4x4.v : 4 x 4 output-stationary systolic array built
// structurally from 16 instances of the PE module (pe.v).
//
//   * Row i of matrix A enters from the left at a_in[i] and moves right
//     (PE(i,j).aout -> PE(i,j+1).ain).
//   * Column j of matrix B enters from the top at b_in[j] and moves down
//     (PE(i,j).bout -> PE(i+1,j).bin).
//   * PE(i,j) accumulates C[i][j] = sum_k A[i][k] * B[k][j] in its cout.
//
// The testbench must skew the inputs (row i delayed by i clocks, column j
// delayed by j clocks) exactly as in the project figure. A and B can have
// any inner dimension K: the array simply accumulates for longer.
//
// Ports are flattened buses (Verilog-2001 has no array ports):
//   a_in [W*i +: W]          -> left input of row i
//   b_in [W*j +: W]          -> top input of column j
//   c_out[A*(4*i+j) +: A]    -> accumulator of PE(i,j) = C[i][j]
//   a_out[W*i +: W]          -> right-hand output of row i  (unused by tb)
//   b_out[W*j +: W]          -> bottom output of column j   (unused by tb)
//============================================================================
`timescale 1ns/1ps
module systolic_array_4x4 #(
    parameter W = 8,
    parameter A = 32,
    parameter N = 4                          // array is N x N (fixed at 4 here)
)(
    input  wire              clk,
    input  wire              reset,
    input  wire [N*W-1:0]    a_in,
    input  wire [N*W-1:0]    b_in,
    output wire [N*N*A-1:0]  c_out,
    output wire [N*W-1:0]    a_out,
    output wire [N*W-1:0]    b_out
);

    // Horizontal links: a_link[i][j] is the 'ain' of PE(i,j); column N is
    // the right-hand edge output of the row.
    wire [W-1:0] a_link [0:N-1][0:N];
    // Vertical links: b_link[i][j] is the 'bin' of PE(i,j); row N is the
    // bottom edge output of the column.
    wire [W-1:0] b_link [0:N][0:N-1];

    genvar i, j;
    generate
        // Connect the external edges
        for (i = 0; i < N; i = i + 1) begin : g_edge_a
            assign a_link[i][0]       = a_in[W*i +: W];
            assign a_out[W*i +: W]    = a_link[i][N];
        end
        for (j = 0; j < N; j = j + 1) begin : g_edge_b
            assign b_link[0][j]       = b_in[W*j +: W];
            assign b_out[W*j +: W]    = b_link[N][j];
        end

        // 4 x 4 grid of processing elements
        for (i = 0; i < N; i = i + 1) begin : g_row
            for (j = 0; j < N; j = j + 1) begin : g_col
                pe #(.W(W), .A(A)) u_pe (
                    .clk   (clk),
                    .reset (reset),
                    .ain   (a_link[i][j]),
                    .bin   (b_link[i][j]),
                    .aout  (a_link[i][j+1]),
                    .bout  (b_link[i+1][j]),
                    .cout  (c_out[A*(N*i+j) +: A])
                );
            end
        end
    endgenerate

endmodule
