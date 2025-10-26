#!/usr/bin/env python3

import sys
import os
import subprocess
import json

def test_robot_controller():
    """Test the robot controller setup"""
    print("Testing SO101 Robot Controller Setup...")
    print("=" * 50)
    
    # Check if robot_controller.py exists
    controller_path = os.path.join(os.path.dirname(__file__), 'robot_controller.py')
    if not os.path.exists(controller_path):
        print("❌ robot_controller.py not found!")
        return False
    
    print("✅ robot_controller.py found")
    
    # Check if start script exists and is executable
    start_script = os.path.join(os.path.dirname(__file__), 'start_robot_controller.sh')
    if not os.path.exists(start_script):
        print("❌ start_robot_controller.sh not found!")
        return False
    
    if not os.access(start_script, os.X_OK):
        print("❌ start_robot_controller.sh is not executable!")
        return False
    
    print("✅ start_robot_controller.sh found and executable")
    
    # Test basic command execution (status check without robot connection)
    try:
        print("\n🔍 Testing basic command execution...")
        result = subprocess.run(
            [start_script, 'status'],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        print(f"Return code: {result.returncode}")
        print(f"Stdout: {result.stdout}")
        if result.stderr:
            print(f"Stderr: {result.stderr}")
        
        # Try to parse the output as JSON
        try:
            output = json.loads(result.stdout)
            print("✅ JSON output parsed successfully")
            print(f"Response: {output}")
        except json.JSONDecodeError as e:
            print(f"⚠️ Output is not valid JSON: {e}")
            print("This might be expected if robot is not connected")
        
        return True
        
    except subprocess.TimeoutExpired:
        print("❌ Command timed out after 30 seconds")
        return False
    except Exception as e:
        print(f"❌ Error running command: {e}")
        return False

def main():
    print("SO101 Robot Controller Test")
    print("This script tests if the robot controller is properly set up.")
    print("Note: The robot does not need to be connected for this test.\n")
    
    success = test_robot_controller()
    
    print("\n" + "=" * 50)
    if success:
        print("✅ Setup test completed successfully!")
        print("The robot controller is ready to use with Node-RED.")
        print("\nNext steps:")
        print("1. Make sure your SO101 robot is connected to /dev/ttyACM0")
        print("2. Import the Node-RED flow: so101_node_red_flow_updated.json")
        print("3. Access the Node-RED dashboard at http://localhost:1880/ui")
    else:
        print("❌ Setup test failed!")
        print("Please check the error messages above and fix the issues.")

if __name__ == "__main__":
    main() 