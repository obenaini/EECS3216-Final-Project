module Project(
    input  logic clk,				// 50 MHz Clock
    input  logic [1:0] switches,	// if Switch=0 then make it Celsius, Swicth=1 then make it Fahrenheit
	 output logic [7:0] leds,		// Allows us to see if the switch is being active
    output logic GPIO_0				// UART UARTtx (GPIO_O) connection to Pico GP9 (pin 12)
);

//connecTtion from FPGA to PICO
	parameter BAUD_RATE = 9600;
	parameter FREQUENCY_OF_CLOK=50000000;
	parameter BAUD_TICK = FREQUENCY_OF_CLOK/BAUD_RATE;
	logic [31:0] baudCounter;
	logic baudTick;

	always_ff @( posedge clk ) begin
		if ( baudCounter >= BAUD_TICK - 1 ) begin
			baudCounter <= 0;
			baudTick <= 1;
		end else begin
			baudCounter <= baudCounter + 1;
			baudTick <= 0;
		end
	end

//THIS connects the UART
//uart_state definistions
	typedef enum logic [2:0] { 
		IDLE, 
		START, 
		DATA, 
		STOP 
	} uart_uart_state_t;
	 
	uart_uart_state_t uart_state = IDLE;

	logic [7:0] charDataUart;			//this stores the 8 bit ASCII character send through UART
	logic [3:0] bitCounterTracker;	//we can trasck the bits that are sending 
	logic UARTtx = 1;						//this actually is the but that will be send over UART
	assign GPIO_0 = UARTtx;				// send the value of the bit through the GPIO
	logic previousValueoftheSwitch;	//tracks the uart_state of the SW
	assign leds = {7'b0, switches[0]};  // Only [0] shows leds turn on based on the position of the SW

	always_ff @(posedge clk) begin
		if (baudTick) begin
			case (uart_state)
			//In this state, it is where we manipulate the change from F to C
				IDLE: begin
					if (switches[0] != previousValueoftheSwitch ) begin
						previousValueoftheSwitch <= switches[0];
						charDataUart <= switches[0] ? "F" : "C";
						uart_state <= START;
					end
				end
				//This state sends the data when we reset the bit 
				START: begin
					UARTtx <= 0;
					bitCounterTracker <= 0;
					uart_state <= DATA;
				end
				//this state sends 1 bit for each baud tick, and after sending all 8 bits, go to the next state
				DATA: begin
					UARTtx <= charDataUart[bitCounterTracker];
					bitCounterTracker <= bitCounterTracker + 1;
						if (bitCounterTracker == 7)
							uart_state <= STOP;
				end
				//finally we send a 1 bit to stop the UART and return back to IDLE
				STOP: begin
					UARTtx <= 1;
					uart_state <= IDLE;
				end
			endcase
        end
    end

endmodule
