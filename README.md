## Goals
The goal with this mini-project is to develop a test strategy for my raspberry pi's that I have laying around. The idea is to deploy a test application on them via docker, log the result, and display the result on a dashboard / GUI of some sort. I have both a pi 4 and pi 5 so I will challenge myself to use the same deployed application capable of running on both, that is smart enough to know what hardware it is sitting on so that it does not test things that do not exist. Eventually, I plan to add support for other devices, such as an FPGA or microcontroller. 

## Project Description
The current state of this project is working support for 7 tests on the Raspberry Pi 5. The tests are:
1. SoC Temperature
    Reads the internal thermal sensor via sysfs. Validates that the Pi 5 processor is operating within a safe range (0°F to 135°F).

2. USB Enumeration
    Uses nsenter to query the host's USB bus, bypassing Docker isolation. Filters out internal root hubs to verify that exactly one external physical device is detected and correctly mounted in the /media directory. Also checks to see if a USB device is found.

3. UART Loopback
    Opens a serial connection on /dev/ttyAMA0 at 115200 baud. Performs a "PING" write/read check to verify TX/RX integrity, requiring a physical loopback connection on the GPIO header.

5. USB Flash R/W
    Performs a data integrity check on the mounted storage. Generates a random 100-character string, writes it to the drive, reads it back for verification, and cleans up the temporary test file. This test is SKIPPED if the USB enumeration test does not find a USB storage device.

6. PWM Loopback
    Generates a 1kHz PWM signal on PWM Channel 0 (GPIO 12) and samples the resulting transitions on a secondary GPIO input (GPIO 6) to verify the hardware clock generator and signal path.

7. Fan Thermal Impact
    Commands the Pi 5 JST fan header to 100% duty cycle via the hwmon driver. It measures the SoC temperature before and after a 5-second burst to confirm a measurable drop, verifying the fan is physically spinning.

It can be run in two different modes, either from a GUI which can select from a list the desired tests, or in a "simulated" factory. Both are detailed below. 

## Standalone App
Running the streamlit application opens a GUI that lists all available tests. Initially, all available tests are selected. They can be unselected. When run is selected, it displays the results of the tests that were just ran. Logs 
are generated that describe failures, if any. 
```
streamlit run app.py
```
Please note this app currently does not run because the way the test list is structured is no longer compatible with the app. 


## Factory Simulator
![Factory Health Monitoring Dashboard](images/dashboard.png)
Deploying the docker application launches a Streamlit dashboard that shows statistics of multiple test runs. In this instance, one test run is treated as one "device". A bash script is used to continuously deploy all available tests onto the Pi, allowing for rapid simulation of a "factory". There is a small stochastic ailure inducer in the main function in testlist.py that will randomly pick a test to fail at a rate of 10%. So, each time the a "run" of tests occurs, there is a 10% chance that a random test will be forced to fail. Additionally, loopback connections can be unplugged mid-test to demonstrate a "real" failure, and to prove to yourself that the test is actually interacting with the hardware, which is pretty satisfying to do! 

# Build & Run 
Manually:
```
docker compose up --build
```
Once ran, press d to detach and run:
```
./factory_simulator
```
If you would like more than 2 runs, modify the RUN_COUNT field at the top of the file.

# Logging Details
Log files are created locally in a folder called logs. Test runs are also stored in a PostgreSQL database, which is what the dashboard reads its data from.

## AI Disclaimer
I used Claude and Gemini to help me spin up this project. Most of the code is touched by AI in some way, but I did have to do some intervening to Python and test automation are both new concepts to me, as my formal background is in hardware development and low level embedded & FPGA stuff. AI has allowed me to experiment and learn these otherwise foreign concepts that I would not have had the opportunity to be exposed to otherwise. 


## Some bugs encountered from AI tool
1. Unable to run UART loopback
    a. Solution: enable in raspi-config 
2. Dashboard only shows 4 results 
    a. Solution: The results stopped displaying after a failure occured, so I ensured each test is ran regardless of the result of the previous one.
3. USB enumeration showing 6 devices, should be 2
    a. Was initially scanning ALL devices, including internal ROOT host devices. Added some string filters to block counting a device that was not external.
4. PWM Loopback Failure
    a. Physical PWM chip was not enabled in config.txt in the Raspi. Less of an AI issue but it is worth noting that the AI was not smart enough to know that this step had to occur before providing the code. The test currently doesn't work for a separate issue, will look into at some point.
5. Logging results stop after failure 
    a. Added continue once an exception was thrown.


## TODO 
- Fix standalone app
- Add screenshot of GUI
- Add lessons learned
- Fix PWM loopback test







