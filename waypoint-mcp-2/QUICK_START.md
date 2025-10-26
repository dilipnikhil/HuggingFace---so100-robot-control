# Quick Start Guide - Motion Recording

## 🚀 Getting Started

### 1. Import Node-RED Flow
```bash
# In Node-RED, go to Menu → Import → Clipboard
# Copy and paste the contents of motion_recorder_flow.json
```

### 2. Start Node-RED (if not running)
```bash
cd /root/robot
node-red
```

### 3. Access the Web Interface
Open your browser and go to: `http://localhost:1880/ui`

## 🎯 Quick Recording Workflow

### Step 1: Start Recording
1. Enter a name for your recording (optional)
2. Click **🔴 Start Recording**
3. Robot torque will be disabled - you can now move it manually

### Step 2: Record Waypoints
1. Move robot to first position
2. Click **📍 Record Waypoint**
3. Move robot to second position  
4. Click **📍 Record Waypoint**
5. Repeat for 3-4 positions total

### Step 3: Stop Recording
1. Click **🛑 Stop Recording**
2. Your motion is now saved!

### Step 4: Play Recording
1. Click **📁 List Recordings** to refresh the list
2. Select your recording from the dropdown
3. Click **▶️ Play Recording**
4. Robot will execute the motion automatically

## 🎮 Button Functions

| Button | Function |
|--------|----------|
| 🔴 Start Recording | Begin recording, disable torque |
| 📍 Record Waypoint | Save current position |
| 🛑 Stop Recording | End recording, save to file |
| 📁 List Recordings | Refresh available recordings |
| ▶️ Play Recording | Execute selected recording |
| 🗑️ Delete Recording | Remove selected recording |

## 📂 File Locations

- **Recordings**: `/root/robot/waypoint-mcp-2/recordings/`
- **CLI Tool**: `/root/robot/waypoint-mcp-2/motion_recorder_cli.py`
- **Node-RED Flow**: `/root/robot/waypoint-mcp-2/motion_recorder_flow.json`

## 🛠️ Command Line Usage

```bash
cd /root/robot/waypoint-mcp-2

# Check status
python3 motion_recorder_cli.py status

# List recordings
python3 motion_recorder_cli.py list_recordings

# Play a recording
python3 motion_recorder_cli.py play_recording --name "your_recording_name"
```

## ⚠️ Safety Reminders

- **Clear workspace** before playing recordings
- **Robot moves immediately** during playback
- **Stay ready to stop** if something goes wrong
- **Check robot is connected** to `/dev/ttyACM1`

## 🔧 Troubleshooting

**Problem**: Robot not responding
- **Solution**: Check `/dev/ttyACM1` exists and robot is powered

**Problem**: Recording not saving
- **Solution**: Check write permissions in the waypoint-mcp-2 directory

**Problem**: Node-RED UI not showing
- **Solution**: Install `node-red-dashboard`: `npm install node-red-dashboard`

**Problem**: Python errors
- **Solution**: Make sure you're in the correct directory and robot is connected

---

**Need help?** Check the full `MOTION_RECORDING_README.md` for detailed information! 