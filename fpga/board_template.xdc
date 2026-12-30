# Illustrative 50 MHz clock. Change with the actual board oscillator.
create_clock -period 20.000 [get_ports clk_i]
# REQUIRED before hardware use: replace example comments with actual package pins
# and correct electrical standards from manufacturer board documentation.
# set_property PACKAGE_PIN <PIN> [get_ports clk_i]
# set_property IOSTANDARD <STANDARD> [get_ports clk_i]
# Assign reset button, 8 switch inputs, 8 LEDs, UART TX and halted LED.
