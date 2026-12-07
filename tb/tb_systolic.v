//============================================================================
// EE 224 Course Project - Part B testbench
// tb_systolic.v : multiplies an (N x K) matrix A by a (K x N) matrix B on the
// 4x4 systolic array and checks the result.
//
//   K = 4  -> Part B(i)  : 4x4 * 4x4
//   K = 8  -> Part B(ii) : 4x8 * 8x4   (same hardware, longer streams)
//
// Input ordering (exactly as in the project figure):
//   During clock cycle t (t = 0,1,2,...), row i of the array is fed
//   A[i][t-i] and column j is fed B[t-j][j]; outside 0..K-1 a 0 is fed.
//   So row 0 gets a00,a01,a02,a03 ; row 1 gets 0,a10,a11,... ; etc.
//   Inputs change on the falling edge, the PEs sample on the rising edge.
//
// 'edge_cnt' counts rising clock edges after feeding starts. The testbench
// records the first edge after which all 16 accumulators equal the
// expected product and prints it: this is the minimum cycle count
// (theory: K + 2N - 2  ->  10 for K=4, 14 for K=8).
//============================================================================
`timescale 1ns/1ps
module tb_systolic;
    parameter K = 4;                         // inner dimension (override with -G)
    localparam N = 4, W = 8, A = 32;

    reg                clk = 0, reset = 1;
    reg  [N*W-1:0]     a_in = 0, b_in = 0;
    wire [N*N*A-1:0]   c_out;
    wire [N*W-1:0]     a_out, b_out;

    systolic_array_4x4 #(.W(W), .A(A), .N(N)) dut (
        .clk(clk), .reset(reset), .a_in(a_in), .b_in(b_in),
        .c_out(c_out), .a_out(a_out), .b_out(b_out));

    always #5 clk = ~clk;

    // ---------------- matrices -------------------------------------------
    reg signed [W-1:0] MA [0:N-1][0:K-1];
    reg signed [W-1:0] MB [0:K-1][0:N-1];
    reg signed [A-1:0] MC [0:N-1][0:N-1];    // golden result
    integer i, j, k, t, edge_cnt, done_edge, errors;

    // ---------------- readable views for the waveform --------------------
    wire signed [W-1:0] a_row0 = a_in[ 7: 0], a_row1 = a_in[15: 8],
                        a_row2 = a_in[23:16], a_row3 = a_in[31:24];
    wire signed [W-1:0] b_col0 = b_in[ 7: 0], b_col1 = b_in[15: 8],
                        b_col2 = b_in[23:16], b_col3 = b_in[31:24];
    wire signed [A-1:0] c00=c_out[A*0+:A],  c01=c_out[A*1+:A],  c02=c_out[A*2+:A],  c03=c_out[A*3+:A];
    wire signed [A-1:0] c10=c_out[A*4+:A],  c11=c_out[A*5+:A],  c12=c_out[A*6+:A],  c13=c_out[A*7+:A];
    wire signed [A-1:0] c20=c_out[A*8+:A],  c21=c_out[A*9+:A],  c22=c_out[A*10+:A], c23=c_out[A*11+:A];
    wire signed [A-1:0] c30=c_out[A*12+:A], c31=c_out[A*13+:A], c32=c_out[A*14+:A], c33=c_out[A*15+:A];
    reg done = 0;                            // goes high when product complete

    function signed [A-1:0] cget(input integer r, input integer c);
        cget = c_out[A*(N*r+c) +: A];
    endfunction

    // returns 1 when every PE holds its final value
    function all_match(input dummy);
        integer r, c;
        begin
            all_match = 1;
            for (r = 0; r < N; r = r + 1)
                for (c = 0; c < N; c = c + 1)
                    if (cget(r,c) !== MC[r][c]) all_match = 0;
        end
    endfunction

    initial begin
        // Deterministic test matrices with positive and negative entries
        for (i = 0; i < N; i = i + 1)
            for (k = 0; k < K; k = k + 1)
                MA[i][k] = (K == 4) ? (4*i + k + 1)              // 1..16
                                    : ((3*i + 5*k) % 17) - 8;    // -8..8
        for (k = 0; k < K; k = k + 1)
            for (j = 0; j < N; j = j + 1)
                MB[k][j] = (K == 4) ? ((k == j) ? 2 : (k + j) % 3 - 1)
                                    : ((7*k + 2*j) % 13) - 6;    // -6..6
        for (i = 0; i < N; i = i + 1)
            for (j = 0; j < N; j = j + 1) begin
                MC[i][j] = 0;
                for (k = 0; k < K; k = k + 1)
                    MC[i][j] = MC[i][j] + MA[i][k] * MB[k][j];
            end

        $display("=== Systolic array test: (%0dx%0d) x (%0dx%0d) ===", N, K, K, N);
        $display("Matrix A:");
        for (i = 0; i < N; i = i + 1) begin
            for (k = 0; k < K; k = k + 1) $write("%5d", MA[i][k]);
            $write("\n");
        end
        $display("Matrix B:");
        for (k = 0; k < K; k = k + 1) begin
            for (j = 0; j < N; j = j + 1) $write("%5d", MB[k][j]);
            $write("\n");
        end

        // reset the array
        @(negedge clk); @(negedge clk); reset = 0;

        // ---- feed the skewed streams; one column of the wavefront per cycle
        edge_cnt = 0; done_edge = -1;
        for (t = 0; t < K + 2*N + 2; t = t + 1) begin
            for (i = 0; i < N; i = i + 1)
                a_in[W*i +: W] = (t-i >= 0 && t-i < K) ? MA[i][t-i] : 0;
            for (j = 0; j < N; j = j + 1)
                b_in[W*j +: W] = (t-j >= 0 && t-j < K) ? MB[t-j][j] : 0;
            @(posedge clk); #1;
            edge_cnt = edge_cnt + 1;
            if (done_edge < 0 && all_match(0)) begin
                done_edge = edge_cnt;
                done = 1;
            end
            @(negedge clk);
        end
        a_in = 0; b_in = 0;

        // ---- report
        errors = 0;
        $display("Result C = A x B from the systolic array (expected in brackets):");
        for (i = 0; i < N; i = i + 1) begin
            for (j = 0; j < N; j = j + 1) begin
                $write("%7d[%5d]", cget(i,j), MC[i][j]);
                if (cget(i,j) !== MC[i][j]) errors = errors + 1;
            end
            $write("\n");
        end
        $display("Product complete after %0d clock cycles (theory K+2N-2 = %0d)",
                 done_edge, K + 2*N - 2);
        if (errors == 0) $display("SYSTOLIC TEST PASSED (K=%0d)", K);
        else             $display("SYSTOLIC TEST FAILED: %0d errors", errors);
        #20 $stop;
    end
endmodule
