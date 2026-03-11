from machine import UART, Pin, I2C
import time
from ahtx0 import AHT10

#start the I2C for the Sensor of Temperature and Sensor
i2c = I2C(0, scl=Pin(1), sda=Pin(0))
sensor = AHT10(i2c) #this will creat the sesor 

#receive the data from the FPGA(De10 Lite Board)
UART_Input_from_FPGA = UART(1, baudrate=9600, rx=Pin(9))  #From FPGA to Pico GP9 (12)

#Displat the F and keep track of weather F or C
Fahrenheitt = False #STArting with C

#a hold of 2 to wait for the sensor
time.sleep(2)

while True:
    if UART_Input_from_FPGA.any(): #we read the UART_Input_from_FPGA input from the FPGA (De10 Board)
        Input_Byte = UART_Input_from_FPGA.read(1) #it reads the 1 bit coming from the FPGA
        if Input_Byte:
            print("Received correctly", Input_Byte)
            if Input_Byte == b'F':
                Fahrenheitt = True
                print("Switched to Fahrenheit (°F)")
            elif Input_Byte == b'C':
                Fahrenheitt = False
                print("Switched to Celsius (°C)")

    try: #this reads the values from the sensor
        temperature_of_Celsius = sensor.temperature  #reads C temperature
        Humidity = sensor.relative_humidity 
        Temperaturee = (temperature_of_Celsius * 9 / 5 + 32) if Fahrenheitt else temperature_of_Celsius
        F_or_C = "°F" if Fahrenheitt else "°C"

        print(f"Temperature: {Temperaturee:.2f}{F_or_C} | Humidity percentage: {Humidity:.2f}%") #print this to view the values

    except Exception as e:
        print("Error in reading sensor:", e) #print this in case sensor doesnt work

    #this will update the sensor data every 2 times
    time.sleep(2) 
