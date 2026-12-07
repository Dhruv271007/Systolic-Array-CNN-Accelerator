//============================================================================
// EE 224 Course Project - Part A testbench
// tb_pe.v : self-checking behavioural testbench for the PE.
//
// Inputs are changed on the FALLING edge so that they are stable from just
// after one rising edge until just before the next (the assumption stated
// in the problem). A software reference model (exp_a, exp_b, exp_c) is
// updated on each rising edge and compared with the DUT outputs.
// Stimulus: positive, negative, zero and extreme (-128, 127) values, plus a
// reset in the middle of the run to show that the accumulator clears.
//============================================================================
`timescale 1ns/1ps
module tb_pe;
    localparam W = 8, A = 32;

    reg                 clk = 0, reset = 1;
    reg  signed [W-1:0] ain = 0, bin = 0;
    wire signed [W-1:0] aout, bout;
    wire signed [A-1:0] cout;

    // reference model
    reg  signed [W-1:0] exp_a = 0, exp_b = 0;
    reg  signed [A-1:0] exp_c = 0;
    integer cycle = 0, errors = 0, k;

    pe #(.W(W), .A(A)) dut (.clk(clk), .reset(reset), .ain(ain), .bin(bin),
                            .aout(aout), .bout(bout), .cout(cout));

    always #5 clk = ~clk;                    // 100 MHz clock, 10 ns period

    // Reference model + checker (runs at every rising edge)
    always @(posedge clk) begin
        cycle <= cycle + 1;
        if (reset) begin
            exp_a <= 0; exp_b <= 0; exp_c <= 0;
        end else begin
            exp_a <= ain; exp_b <= bin; exp_c <= exp_c + ain * bin;
        end
    end
    always @(negedge clk) begin               // compare half a cycle later
        if (cycle > 0 && (aout !== exp_a || bout !== exp_b || cout !== exp_c)) begin
            errors = errors + 1;
            $display("MISMATCH @%0t: aout=%0d(%0d) bout=%0d(%0d) cout=%0d(%0d)",
                     $time, aout, exp_a, bout, exp_b, cout, exp_c);
        end
    end

    // Stimulus table: (ain, bin) pairs applied one per clock
    reg signed [W-1:0] sa [0:11];
    reg signed [W-1:0] sb [0:11];
    initial begin
        sa[0]=  3; sb[0]=  2;     //  +6
        sa[1]=  5; sb[1]= -4;     // -20
        sa[2]= -7; sb[2]= -3;     // +21
        sa[3]= 10; sb[3]= 10;     //+100
        sa[4]=  0; sb[4]= 99;     //   0
        sa[5]=127; sb[5]=127;     //+16129
        sa[6]=-128;sb[6]=127;     //-16256
        sa[7]=-128;sb[7]=-128;    //+16384
        sa[8]=  1; sb[8]=  1;
        sa[9]=  2; sb[9]=  2;
        sa[10]= 3; sb[10]= 3;
        sa[11]= 4; sb[11]= 4;
    end

    initial begin
        $timeformat(-9, 0, " ns", 6);
        $display("=== PE testbench ===");
        // hold reset for two rising edges
        @(negedge clk); @(negedge clk); reset = 0;
        // first 8 vectors
        for (k = 0; k < 8; k = k + 1) begin
            ain = sa[k]; bin = sb[k];
            @(negedge clk);
            $display("t=%t  ain=%4d bin=%4d | aout=%4d bout=%4d cout=%0d",
                     $time, ain, bin, aout, bout, cout);
        end
        // apply a synchronous reset for one cycle
        ain = 0; bin = 0; reset = 1; @(negedge clk); reset = 0;
        $display("t=%t  reset applied -> cout=%0d", $time, cout);
        // remaining vectors: 1+4+9+16 = 30
        for (k = 8; k < 12; k = k + 1) begin
            ain = sa[k]; bin = sb[k];
            @(negedge clk);
            $display("t=%t  ain=%4d bin=%4d | aout=%4d bout=%4d cout=%0d",
                     $time, ain, bin, aout, bout, cout);
        end
        ain = 0; bin = 0;
        @(negedge clk); @(negedge clk);
        $display("Final cout = %0d (expected 30)", cout);
        if (errors == 0) $display("PE TEST PASSED (0 mismatches)");
        else             $display("PE TEST FAILED (%0d mismatches)", errors);
        $stop;
    end
endmodule
