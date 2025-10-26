#!/bin/bash

# Script to properly start the robot controller with conda environment
# This addresses the "conda init" error seen in Node-RED logs

cd /root/robot/automate_robot

# Source conda initialization
source /root/ENTER/etc/profile.d/conda.sh

# Activate the robot environment
conda activate robot

# Run the robot controller with all provided arguments
python robot_controller.py "$@" 