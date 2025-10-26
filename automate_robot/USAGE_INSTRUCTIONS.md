# SO101 Robot Arm Node-RED Controller

## Overview
This system provides a Node-RED interface to control the SO101 robot arm with simple button clicks and automated workflows.

## Files Created
- `robot_controller.py` - Main Python controller for the robot
- `start_robot_controller.sh` - Shell script that properly activates conda environment
- `so101_node_red_flow_updated.json` - Node-RED flow configuration
- `test_setup.py` - Test script to verify setup
- `requirements.txt` - Python dependencies

## Setup Instructions

### 1. Hardware Setup
- Connect your SO101 robot arm to USB port (should appear as `/dev/ttyACM0`)
- Ensure robot is powered on and ready

### 2. Software Setup  
- Make sure the conda environment 'robot' is set up with required dependencies
- Verify Node-RED is installed and running

### 3. Import Node-RED Flow
1. Open Node-RED at `http://localhost:1880`
2. Go to Menu → Import
3. Select the file `so101_node_red_flow_updated.json`
4. Deploy the flow

### 4. Access Dashboard
- Navigate to `http://localhost:1880/ui`
- You should see the "SO101 Robot Dashboard"

## Using the Interface

### Basic Controls
1. **Connect Robot** - Establishes connection to the robot arm
2. **Get Status** - Checks current connection status and position
3. **Test Small Movement** - Performs a small movement to verify functionality
4. **Disconnect Robot** - Safely disconnects from the robot

### Usage Workflow
1. Click "Connect Robot" first
2. Wait for success message
3. Click "Test Small Movement" to verify robot is working
4. Robot will move shoulder pan joint by 10 degrees and return
5. Click "Disconnect Robot" when finished

## Troubleshooting

### Port Issues
If you get "could not open port /dev/ttyACM0" error:
- Check if robot is connected and powered on
- Try different USB port
- Check if port exists: `ls /dev/ttyACM*`
- You may need to adjust permissions: `sudo chmod 666 /dev/ttyACM0`

### Conda Environment Issues
- The shell script handles conda activation automatically
- If issues persist, manually activate: `conda activate robot`

### Node-RED Issues
- Ensure Node-RED dashboard is installed: `npm install node-red-dashboard`
- Check Node-RED logs for specific error messages
- Restart Node-RED if needed

## Command Line Usage
You can also test the robot controller directly:

```bash
# Test connection (robot doesn't need to be connected)
./start_robot_controller.sh status

# Connect to robot
./start_robot_controller.sh connect

# Perform test movement
./start_robot_controller.sh test

# Disconnect
./start_robot_controller.sh disconnect
```

## Safety Notes
- Always ensure robot workspace is clear before testing movements
- Start with small test movements before attempting larger motions
- Keep emergency stop accessible
- Disconnect robot when not in use

## Next Steps
Once basic functionality is verified, you can:
- Add more complex movement patterns
- Integrate with sensors or cameras
- Create automated sequences
- Add manual position controls 