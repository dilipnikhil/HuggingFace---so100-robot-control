#!/usr/bin/env python3

import os
import subprocess
import sys

def make_executable():
    """Make the robot motion API script executable."""
    try:
        os.chmod('robot_motion_api.py', 0o755)
        print("✅ Made robot_motion_api.py executable")
    except Exception as e:
        print(f"❌ Error making robot_motion_api.py executable: {e}")

def test_robot_connection():
    """Test if the robot can be connected to."""
    print("\n🔍 Testing robot connection...")
    try:
        result = subprocess.run(['python3', 'robot_motion_api.py', '--action', 'list'], 
                              capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print("✅ Robot API script works!")
            print("Output:", result.stdout.strip())
        else:
            print("⚠️ Robot API script ran but returned error:")
            print("Error:", result.stderr.strip())
    except subprocess.TimeoutExpired:
        print("⚠️ Robot connection test timed out (this is normal if robot is not connected)")
    except Exception as e:
        print(f"❌ Error testing robot connection: {e}")

def show_instructions():
    """Show instructions for using the Node-RED flow."""
    print("""
🤖 Robot Motion Control Node-RED Flow Setup Complete!

📋 SETUP INSTRUCTIONS:

1. Import the flow into Node-RED:
   - Copy the contents of 'robot_flows.json'
   - In Node-RED, go to Menu > Import
   - Paste the JSON content
   - Click 'Import'

2. The flow includes 4 main workflows:

   🎬 WORKFLOW 1: Record Motion (30 seconds)
   - Click the "🎬 Start Recording (30s)" inject node
   - Manually move your robot while recording is active
   - Motion will be saved as 'auto_recorded.json'

   ▶️ WORKFLOW 2: Replay Last Motion  
   - Click the "▶️ Replay Last Motion" inject node
   - Replays the most recently recorded motion

   📋 WORKFLOW 3: List All Motions
   - Click the "📋 List All Motions" inject node
   - Shows all saved motion files in the motion_capture folder

   📂 WORKFLOW 4: Load Specific Motion
   - Click the "📂 Load Specific Motion" inject node
   - Edit the "Set Filename" function node to change which file to load
   - Default is set to 'test.json' - change this to your desired filename

🔧 CUSTOMIZATION:

To change the filename in Workflow 4:
1. Double-click the "Set Filename" function node
2. Edit this line: let filename = 'test.json';
3. Change 'test.json' to your desired motion file
4. Click 'Done' and 'Deploy'

📁 MOTION FILES:
- All motion files are saved in the 'motion_capture/' directory
- Files are in JSON format
- You can copy existing motion files from your motion_capture folder

⚙️ PARAMETERS:
- Recording duration: 30 seconds (can be changed in the exec node command)
- Replay speed: 0.2 seconds between positions (adjustable)
- Robot port: /dev/ttyACM1 (default, can be modified in commands)

🚀 USAGE:
1. Make sure your robot is connected and calibrated
2. Use the inject nodes to trigger each workflow
3. Check the debug sidebar for output messages
4. Monitor the flow execution in the Node-RED debug panel

💡 TIPS:
- Start with Workflow 3 to see existing motion files
- Record simple motions first to test the system
- Make sure the robot has enough space to move during recording
- The robot torque will be disabled during recording for manual movement
""")

def main():
    print("🤖 Setting up Robot Motion Control for Node-RED...")
    
    # Make the API script executable
    make_executable()
    
    # Test the robot connection
    test_robot_connection()
    
    # Show setup instructions
    show_instructions()
    
    print("\n✅ Setup complete! Import robot_flows.json into Node-RED to get started.")

if __name__ == "__main__":
    main() 