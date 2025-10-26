# Motion Recording Workflow for SO100 Robot

This workflow allows you to record and playback robot motions using a simple Node-RED interface.

## Files Created

1. **`motion_recorder.py`** - Main motion recording class (for programmatic use)
2. **`motion_recorder_cli.py`** - Command-line interface for Node-RED integration
3. **`motion_recorder_flow.json`** - Node-RED flow for the web interface

## How It Works

### Recording Process
1. **Start Recording**: Click "🔴 Start Recording" to begin
   - Robot torque is disabled so you can move it manually
   - Optionally enter a name for your recording
   
2. **Record Waypoints**: Move the robot to desired positions and click "📍 Record Waypoint"
   - Records the current joint positions
   - You can record 3-4 waypoints (or more) for your motion sequence
   
3. **Stop Recording**: Click "🛑 Stop Recording" to save the motion
   - Saves all waypoints to a JSON file in the `recordings/` directory

### Playback Process
1. **List Recordings**: Click "📁 List Recordings" to see available motions
2. **Select Recording**: Choose from the dropdown menu
3. **Play Recording**: Click "▶️ Play Recording" to execute the motion
   - Robot torque is enabled automatically
   - Robot smoothly interpolates between waypoints

## Node-RED Setup

1. **Import the Flow**: Import `motion_recorder_flow.json` into Node-RED
2. **Install Dashboard**: Make sure `node-red-dashboard` is installed
3. **Access UI**: Go to `http://localhost:1880/ui` to see the interface

## Manual CLI Usage

You can also use the CLI directly:

```bash
# Start recording
python3 motion_recorder_cli.py start_recording --name "my_motion"

# Record waypoints (run this multiple times)
python3 motion_recorder_cli.py record_waypoint

# Stop recording
python3 motion_recorder_cli.py stop_recording

# List recordings
python3 motion_recorder_cli.py list_recordings

# Play a recording
python3 motion_recorder_cli.py play_recording --name "my_motion"

# Delete a recording
python3 motion_recorder_cli.py delete_recording --name "my_motion"

# Check status
python3 motion_recorder_cli.py status
```

## Recording Directory Structure

```
recordings/
├── recorder_state.json        # Current recording state
├── my_motion_20241219.json   # Your recorded motions
└── pick_and_place.json       # More recordings...
```

## Workflow Example

1. **Preparation**: Make sure robot is connected to `/dev/ttyACM1`
2. **Start Recording**: Enter name like "pick_and_place" and click start
3. **Record Positions**: 
   - Move robot to approach position → Record Waypoint
   - Move robot to pick position → Record Waypoint  
   - Move robot to lift position → Record Waypoint
   - Move robot to place position → Record Waypoint
4. **Stop Recording**: Click stop to save
5. **Playback**: Select "pick_and_place" from dropdown and click play

## Features

- **State Persistence**: Recording state is saved between sessions
- **Error Handling**: Clear error messages for troubleshooting
- **Smooth Motion**: Interpolation between waypoints for natural movement
- **Web Interface**: Easy-to-use buttons and status displays
- **Recording Management**: List, play, and delete recordings

## Troubleshooting

- **Robot Not Connected**: Check that `/dev/ttyACM1` exists and robot is powered
- **Permission Errors**: Make sure the script has write permissions to the recordings directory
- **Motion Errors**: Ensure robot is in a safe position before starting playback
- **Node-RED Issues**: Check that all required nodes are installed

## Safety Notes

- ⚠️ **Always ensure workspace is clear** before playing recordings
- ⚠️ **Robot will move immediately** when playing - be ready to stop if needed
- ⚠️ **Check joint limits** - extreme positions may cause errors
- ⚠️ **Manual movement only during recording** - torque is disabled for safety 