PYTHON ?= python3
IVERILOG ?= iverilog
VVP ?= vvp
CROSS ?= riscv32-unknown-elf-
RTL = rtl/core/rv32_core.sv rtl/peripherals/nf_timer.sv rtl/peripherals/nf_uart_tx.sv rtl/nileforge_soc.sv
.PHONY: all firmware model test rtl-test differential waveform verify c-demo c-verify clean
all: test
firmware:
	$(PYTHON) firmware/examples/build_images.py
model: firmware
	$(PYTHON) -m model.soc firmware/images/demo.hex --gpio 0xa5
test: firmware
	$(PYTHON) -m unittest discover -s tests -v
rtl-test: firmware
	mkdir -p build
	$(IVERILOG) -g2012 -s tb_soc -o build/tb_soc.vvp $(RTL) tb/tb_soc.sv
	$(VVP) build/tb_soc.vvp
	$(IVERILOG) -g2012 -s tb_peripherals -o build/tb_peripherals.vvp $(RTL) tb/tb_peripherals.sv
	$(VVP) build/tb_peripherals.vvp
differential: firmware
	IVERILOG=$(IVERILOG) VVP=$(VVP) $(PYTHON) tools/differential.py --count 48
waveform: rtl-test
	$(VVP) build/tb_soc.vvp +VCD
verify: test rtl-test differential
c-demo:
	mkdir -p build
	$(CROSS)gcc -march=rv32i -mabi=ilp32 -Os -ffreestanding -fno-builtin -nostdlib -nostartfiles -Wl,--no-relax -T firmware/sdk/link.ld -I firmware/sdk firmware/sdk/start.S firmware/examples/hello.c -o build/hello.elf
	$(CROSS)objcopy -O binary build/hello.elf build/hello.bin
	$(PYTHON) tools/bin_to_hex.py build/hello.bin build/hello.hex
c-verify: c-demo
	$(IVERILOG) -g2012 -s tb_c_sdk -o build/tb_c_sdk.vvp $(RTL) tb/tb_c_sdk.sv
	$(PYTHON) tools/check_c_sdk.py --vvp "$(VVP)"
clean:
	rm -rf build
