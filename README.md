# SO100/SO101 Robot Arm Control System

A comprehensive robotics control system for the SO100/SO101 robot arms, featuring motion recording, playback automation, Node-RED integration, and waypoint-based control.

<p align="center">
  <img src="s100 robot.gif" alt="SO100 Robot in Action" width="600"/>
</p>

## 🤖 Overview

This project provides multiple interfaces for controlling and programming the SO100/SO101 robot arm:

- **Motion Capture & Replay**: Record robot movements and replay them with precise interpolation
- **Node-RED Automation**: Visual flow-based programming for robot workflows
- **MCP Server**: Model Context Protocol server for waypoint management
- **Python Client Library**: Low-level API for direct robot control

## 📁 Project Structure

```
robot/
├── so100_client.py              # Main Python client for SO100 robot control
├── test_movement.py             # Motion recording and replay script
├── debug_movement.py            # Debugging tools for robot movements
├── setup_robot_flows.py         # Node-RED flow setup utility
├── automate_robot/              # Node-RED integration
│   ├── robot_controller.py      # Robot controller for Node-RED
│   ├── so101_node_red_flow_updated.json
│   └── USAGE_INSTRUCTIONS.md
├── motion_capture/              # Saved motion sequences (JSON)
├── waypoint-mcp-2/              # MCP server for waypoint control
│   ├── main.py                  # MCP server entry point
│   ├── motion_recorder.py       # Motion recording utilities
│   └── README.md
└── lerobot/                     # LeRobot library (Hugging Face)
```

## 🚀 Quick Start

### Prerequisites

- SO100/SO101 robot arm connected via USB (typically `/dev/ttyACM0` or `/dev/ttyACM1`)
- Python 3.8+ with conda environment
- Node-RED (for automation features)
- Robot calibration file at: `~/.cache/huggingface/lerobot/calibration/robots/so101_follower/my_robot_arm.json`

### Basic Usage

#### 1. Test Robot Connection

```bash
python so100_client.py
```

#### 2. Record a Motion Sequence

```bash
# Record 30 seconds of motion
python test_movement.py

# Record with custom filename
python test_movement.py --name my_motion --speed 0.2
```

#### 3. Replay a Recorded Motion

```bash
# List available motions
python test_movement.py --list

# Play specific motion
python test_movement.py --load motion_capture/test.json --speed 0.2
```

#### 4. Debug Movement Issues

```bash
# Test basic movement
python debug_movement.py --test-basic

# Test replay with detailed feedback
python debug_movement.py --test-replay motion_capture/test.json
```

## 🔧 Core Components

### SO100 Client (`so100_client.py`)

The main Python client providing low-level control of the SO100/SO101 robot.

**Features:**
- Joint position reading and writing (in radians)
- Automatic calibration loading
- Waypoint interpolation
- Joint limit enforcement
- Support for both follower and leader configurations

**Example:**
```python
from so100_client import SO100Client

# Initialize client
client = SO100Client(port="/dev/ttyACM0")

# Read current joint positions
joints = client.read_joints()
print(f"Current position: {joints}")

# Write joint positions (in radians)
target_joints = [0.0, 0.5, -0.5, 0.0, 0.0, 0.0]
client.write_joints(target_joints)

# Smooth interpolation between waypoints
client.interpolate_waypoint(joints, target_joints, steps=50)
```

### Motion Recording (`test_movement.py`)

Record robot motions by manually moving the arm with torque disabled, then replay them.

**Key Features:**
- Records at 10Hz (100ms intervals)
- Saves to JSON format in `motion_capture/` directory
- Configurable replay speed
- Support for multiple replays

**Command Line Options:**
```bash
--speed 0.2              # Replay speed (seconds between positions)
--load filename.json     # Load and replay a saved motion
--list                   # List all saved motions
--name motion_name       # Save with specific name
```

**Recorded Format:**
```json
[
  {
    "shoulder_pan.pos": 0.0,
    "shoulder_lift.pos": 45.0,
    "elbow_flex.pos": -30.0,
    "wrist_flex.pos": 0.0,
    "wrist_roll.pos": 0.0,
    "gripper.pos": 0.0
  },
  ...
]
```

### Node-RED Automation (`automate_robot/`)

Visual flow-based programming interface for robot control.

**Setup:**
1. Import `so101_node_red_flow_updated.json` into Node-RED
2. Access dashboard at `http://localhost:1880/ui`
3. Use button controls to interact with the robot

**Available Workflows:**
- 🎬 **Record Motion**: 30-second recording with manual movement
- ▶️ **Replay Motion**: Play back recorded motions
- 📋 **List Motions**: Show all saved motion files
- 📂 **Load Specific Motion**: Load and play named motion file

**Command Line Testing:**
```bash
./start_robot_controller.sh status    # Check connection
./start_robot_controller.sh connect   # Connect to robot
./start_robot_controller.sh test      # Test movement
./start_robot_controller.sh disconnect
```

### MCP Server (`waypoint-mcp-2/`)

Model Context Protocol server for waypoint-based robot control.

**Tools Provided:**
- `read_waypoint`: Read current robot position as a waypoint
- `play_waypoint`: Execute waypoint sequences with interpolation
- `get_joint_limits`: Get joint angle constraints

**Starting the Server:**
```bash
cd waypoint-mcp-2

# HTTP mode (recommended for development)
python main.py --transport streamable-http --port 8080

# STDIO mode (for MCP clients)
python main.py --transport stdio
```

**Example Usage:**
```python
# Read current position
waypoint = call_tool("read_waypoint", {"name": "home"})

# Play single waypoint
result = call_tool("play_waypoint", {
    "waypoint_data": {"joints": [0, 90, -45, 0, 0, 0]}
})

# Play sequence from file
result = call_tool("play_waypoint", {
    "waypoint_data": "motion_capture/test.json"
})
```

## 📊 Motion Capture Files

All recorded motions are stored in the `motion_capture/` directory as JSON files:

- `test.json` - Basic test motion
- `hi.json` / `hi_waypoints.json` - "Hi" waving motion
- `smile.json` / `smile_waypoints.json` - Smile gesture
- `product_workflow.json` - Product handling workflow
- `auto_recorded.json` - Latest auto-recorded motion

## 🔌 Hardware Setup

### Connection
- Connect SO100/SO101 robot to USB port
- Robot should appear as `/dev/ttyACM0` or `/dev/ttyACM1`
- Ensure robot is powered on before connecting

### Permissions
```bash
# Grant serial port access (may be required)
sudo chmod 666 /dev/ttyACM0
sudo usermod -a -G dialout $USER
```

### Calibration
The robot requires a calibration file. If not present, it will be automatically generated on first connection:
```
~/.cache/huggingface/lerobot/calibration/robots/so101_follower/my_robot_arm.json
```

## ⚙️ Configuration

### Joint Limits
Define safe operation ranges in `so100_client.py`:
```python
limits = [
    (-180, 180),  # shoulder_pan
    (-90, 90),    # shoulder_lift
    (-135, 135),  # elbow_flex
    (-90, 90),    # wrist_flex
    (-180, 180),  # wrist_roll
    (0, 100)      # gripper
]
client = SO100Client(port="/dev/ttyACM0", limits=limits)
```

### Calibration Offset
Hardware-specific calibration offset in `so100_client.py`:
```python
OFFSET = [3.5926674e-02, 1.7880281e+00, -1.5459236e+00, 
          -6.0479313e-01, 7.6940347e-04, 0]
```

### Replay Speed
Adjust interpolation speed when replaying motions:
```python
recorder = MotionRecorder(robot, speed=0.2)  # 0.2 seconds between positions
```

## 🛡️ Safety

**⚠️ IMPORTANT SAFETY WARNINGS:**

1. **Clear Workspace**: Always ensure the robot's workspace is clear before executing movements
2. **Emergency Stop**: Keep the emergency stop button accessible at all times
3. **Torque Control**: Robot torque is disabled during recording to allow manual movement
4. **Joint Limits**: Verify joint positions are within safe ranges before execution
5. **Supervision**: Never leave the robot operating unattended
6. **Power Safety**: Ensure robot is properly powered and grounded

## 🐛 Troubleshooting

### Robot Not Connecting

```bash
# Check if device exists
ls -l /dev/ttyACM*

# Check permissions
sudo chmod 666 /dev/ttyACM0

# Try different port
python so100_client.py  # Edit port in file
```

### Calibration Issues

```bash
# Force recalibration
python -c "
from so100_client import SO100Client
client = SO100Client(port='/dev/ttyACM0', force_calibration=True)
"
```

### Motion Not Playing Correctly

```bash
# Debug with detailed feedback
python debug_movement.py --test-replay motion_capture/test.json

# Verify joint positions
python debug_movement.py --test-basic
```

### Node-RED Issues

```bash
# Install Node-RED dashboard
npm install node-red-dashboard

# Restart Node-RED
node-red-stop
node-red-start
```

## 📚 Dependencies

### Python Packages
- `lerobot` - Hugging Face LeRobot library
- `numpy` - Numerical computing
- `pyserial` - Serial communication

### System Requirements
- Linux (tested on WSL2)
- USB port access for robot connection
- Node-RED for automation features

## 🔗 Related Resources

- [LeRobot Documentation](https://huggingface.co/docs/lerobot)
- [SO-101 Robot Build Guide](https://huggingface.co/docs/lerobot/so101)
- [Node-RED Documentation](https://nodered.org/docs/)

## 📝 License

This project is part of the LeRobot ecosystem and follows the Apache 2.0 license.

## 🤝 Contributing

This is a personal robotics project. Feel free to fork and adapt for your own SO100/SO101 robot experiments!

## ✨ Features Summary

✅ Low-level robot control via Python API  
✅ Motion recording at 10Hz with manual positioning  
✅ Smooth waypoint interpolation and replay  
✅ Node-RED visual programming interface  
✅ MCP server for AI/agent integration  
✅ Automatic calibration management  
✅ Multiple saved motion sequences  
✅ Debugging and diagnostic tools  
✅ Joint limit safety enforcement  
✅ Support for both follower and leader configurations  

---

**Built with ❤️ for robotics experimentation and learning**

