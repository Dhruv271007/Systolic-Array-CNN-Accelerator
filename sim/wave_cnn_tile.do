# ModelSim GUI script: Part C(ii) - first conv1 tiles of image 0 on the array
onbreak {resume}
transcript on
vlib work
vlog +incdir+../data ../rtl/pe.v ../rtl/systolic_array_4x4.v ../tb/tb_cnn.v
vsim -voptargs=+acc work.tb_cnn +NRUN=1
configure wave -namecolwidth 150 -valuecolwidth 70 -timelineunits ns -signalnamewidth 1
add wave clk reset
add wave -radix unsigned -color orange layer_id img_id tiles
add wave -color red tile_done
add wave -radix decimal tile_errors
add wave -divider "a_in : im2col rows of the image (pixels 0..127)"
add wave -radix decimal -color cyan a_row0 a_row1 a_row2 a_row3
add wave -divider "b_in : conv1 kernel weights (int8)"
add wave -radix decimal -color violet b_col0 b_col1 b_col2 b_col3
add wave -divider "PE accumulators (row 0 and row 3)"
add wave -radix decimal -color yellow c00 c01 c02 c03 c30 c31 c32 c33
# conv1 tiles 96 and 97 (output pixels 192-195 = row 7 of the 26x26 map, on the digit stroke;
# each tile is K+6+1 = 16 clocks = 160 ns): first the 4 kernels 0-3, then kernel 4
set zoomrange {15370ns 15710ns}
source capture.tcl

