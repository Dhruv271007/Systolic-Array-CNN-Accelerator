# ModelSim GUI script: Part A waveform (PE)
onbreak {resume}
transcript on
vlib work
vlog ../rtl/pe.v ../tb/tb_pe.v
vsim -voptargs=+acc work.tb_pe
configure wave -namecolwidth 170 -valuecolwidth 90 -timelineunits ns -signalnamewidth 1
add wave -divider "Clock / reset"
add wave clk reset
add wave -divider "PE inputs"
add wave -radix decimal ain bin
add wave -divider "PE outputs (registered)"
add wave -radix decimal -color yellow dut/aout dut/bout dut/cout
add wave -divider "Reference model"
add wave -radix decimal exp_a exp_b exp_c
add wave -radix unsigned cycle errors
source capture.tcl

