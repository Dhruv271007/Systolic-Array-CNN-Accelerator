# ModelSim GUI script: Part C(ii) - all 100 test images through the array
onbreak {resume}
transcript on
vlib work
vlog +incdir+../data ../rtl/pe.v ../rtl/systolic_array_4x4.v ../tb/tb_cnn.v
vsim work.tb_cnn
set nowave 1
source capture.tcl
