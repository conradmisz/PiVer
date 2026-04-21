#!/bin/bash

echo "Starting Production Floor Simulation..."
RUN_COUNT=2

for i in $(seq 1 $RUN_COUNT)
do
   echo "Testing Unit #$i..."
   
   # Run the container, execute the script, then remove the container (--rm)
   docker compose run --rm validator python3 testlist.py
   
   echo "Unit #$i complete. Cooling down for next unit..."
   sleep 2 # Simulate the physical swap of a device on the line
done

echo "Simulation finished. $RUN_COUNT data points collected."