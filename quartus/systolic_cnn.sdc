# 100 MHz target clock for the systolic array
create_clock -name clk -period 10.000 [get_ports clk]
derive_clock_uncertainty
