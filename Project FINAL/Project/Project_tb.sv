`timescale 1ns / 1ps

module Project_tb;
	//inputs are regs
	reg clk;					// 50 MHz Clock
	reg [1:0] switches;	// if Switch=0 then make it Celsius, Swicth=1 then make it Fahrenheit
	//outputs are wires
	wire [7:0] leds;		// Allows us to see if the switch is being active
	wire GPIO_0;			// UART UARTtx (GPIO_O) connection to Pico GP9 (pin 12)

	//Connect to the main module
    Project uut (.clk(clk), .switches(switches), .leds(leds), .GPIO_0(GPIO_0));
	
	//This is the clock
	always #10 clk = ~clk;
    
	initial begin

		//Inital state, the switches start SW=0
		//This also means that we are in the Celsius units as SW=0
		switches = 2'b00;
		#20;//20 ns

		//The switch is ON = 1, this will put it in Fahrenheit units
		switches[0] = 1;
		#20;//20 ns

		//The switch is OFF = 0, this will put it in Celsius units
		switches[0] = 0;
		#20;//20 ns

		//The switch is ON = 1, this will put it in Fahrenheit units
		switches[0] = 1;
		#20;//20 ns
		  
		$finish;
	end
endmodule 