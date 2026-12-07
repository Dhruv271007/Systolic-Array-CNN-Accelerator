# Shared wave setup for the systolic-array testbench. Expects Tcl var K.
onbreak {resume}
transcript on
vlib work
vlog ../rtl/pe.v ../rtl/systolic_array_4x4.v ../tb/tb_systolic.v
vsim -voptargs=+acc -GK=$K work.tb_systolic
configure wave -namecolwidth 150 -valuecolwidth 70 -timelineunits ns -signalnamewidth 1
add wave clk reset
add wave -radix unsigned -color orange edge_cnt
add wave -color red done
add wave -divider "Left inputs a_in (row i, skewed by i)"
add wave -radix decimal -color cyan a_row0 a_row1 a_row2 a_row3
add wave -divider "Top inputs b_in (column j, skewed by j)"
add wave -radix decimal -color violet b_col0 b_col1 b_col2 b_col3
add wave -divider "PE accumulators c_ij = C(i,j)"
add wave -radix decimal -color yellow c00 c01 c02 c03 c10 c11 c12 c13
add wave -radix decimal -color yellow c20 c21 c22 c23 c30 c31 c32 c33
source capture.tcl
