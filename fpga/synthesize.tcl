# Synthesis starter only; no bitstream or timing-closure assertion.
# Run from the repository root: vivado -mode batch -source fpga/synthesize.tcl -tclargs <part>
if {$argc != 1} { error "Supply a supported Vivado part" }
set part [lindex $argv 0]
file mkdir build/fpga
read_verilog -sv [list rtl/core/rv32_core.sv rtl/peripherals/nf_uart_tx.sv rtl/peripherals/nf_timer.sv rtl/nileforge_soc.sv fpga/nileforge_fpga_top.sv]
read_xdc fpga/board_template.xdc
synth_design -top nileforge_fpga_top -part $part
report_utilization -file build/fpga/utilization.rpt
report_timing_summary -file build/fpga/timing.rpt
write_checkpoint -force build/fpga/synth.dcp
