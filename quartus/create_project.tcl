# Creates and compiles the Quartus Prime Lite 18.1 project for the
# 4x4 systolic array.   Run:  quartus_sh -t create_project.tcl
#
# Target device: Cyclone IV E EP4CE22F17C6 (DE0-Nano). Change FAMILY/DEVICE
# below for a different board. The 512-bit c_out bus and the data buses are
# made VIRTUAL pins so that the full fit/timing flow runs without a pin-out
# (this project is about behavioural simulation, not a board demo).
load_package flow
set PROJ systolic_cnn
set TOP  systolic_array_4x4

if {[project_exists $PROJ]} { project_open -revision $TOP $PROJ } else { project_new -revision $TOP $PROJ }

set_global_assignment -name FAMILY "Cyclone IV E"
set_global_assignment -name DEVICE EP4CE22F17C6
set_global_assignment -name TOP_LEVEL_ENTITY $TOP
set_global_assignment -name PROJECT_OUTPUT_DIRECTORY output_files
set_global_assignment -name VERILOG_INPUT_VERSION VERILOG_2001

# design files
set_global_assignment -name VERILOG_FILE ../rtl/pe.v
set_global_assignment -name VERILOG_FILE ../rtl/systolic_array_4x4.v
set_global_assignment -name SDC_FILE systolic_cnn.sdc

# virtual pins for the wide data buses (clk/reset stay real pins)
foreach bus {a_in b_in c_out a_out b_out} {
    set_instance_assignment -name VIRTUAL_PIN ON -to "${bus}[*]"
}

# ---- simulation settings (Tools > Run Simulation Tool > RTL Simulation) ----
set_global_assignment -name EDA_SIMULATION_TOOL "ModelSim-Altera (Verilog)"
set_global_assignment -name EDA_OUTPUT_DATA_FORMAT "VERILOG HDL" -section_id eda_simulation
set_global_assignment -name EDA_TIME_SCALE "1 ps" -section_id eda_simulation
set_global_assignment -name EDA_TEST_BENCH_ENABLE_STATUS TEST_BENCH_MODE -section_id eda_simulation
set_global_assignment -name EDA_NATIVELINK_SIMULATION_TEST_BENCH tb_systolic -section_id eda_simulation
foreach tb {tb_pe tb_systolic} {
    set_global_assignment -name EDA_TEST_BENCH_NAME $tb -section_id eda_simulation
    set_global_assignment -name EDA_DESIGN_INSTANCE_NAME dut -section_id $tb
    set_global_assignment -name EDA_TEST_BENCH_RUN_SIM_FOR "1 us" -section_id $tb
    set_global_assignment -name EDA_TEST_BENCH_MODULE_NAME $tb -section_id $tb
    set_global_assignment -name EDA_TEST_BENCH_FILE ../tb/${tb}.v -section_id $tb
}

export_assignments
execute_flow -compile
project_close
