#!/usr/bin/env python3

import sys
import os
import json
import argparse
import time
from pathlib import Path

# Add the lerobot path to sys.path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'lerobot'))

from lerobot.common.robots.so101_follower import SO101Follower, SO101FollowerConfig
from lerobot.common.motors import MotorCalibration

class SO101Controller:
    def __init__(self, port="/dev/ttyACM0"):
        self.port = port
        self.robot = None
        self.calibration = None
        
    def load_calibration(self):
        """Load robot calibration from the default location."""
        calibration_path = Path.home() / '.cache/huggingface/lerobot/calibration/robots/so101_follower/my_robot_arm.json'
        
        if not calibration_path.exists():
            return {"error": f"Calibration file not found at {calibration_path}"}
            
        try:
            with open(calibration_path, 'r') as f:
                data = json.load(f)
            
            calibration = {}
            for motor_name, motor_data in data.items():
                calibration[motor_name] = MotorCalibration(
                    id=motor_data['id'],
                    drive_mode=motor_data['drive_mode'],
                    homing_offset=motor_data['homing_offset'],
                    range_min=motor_data['range_min'],
                    range_max=motor_data['range_max']
                )
            self.calibration = calibration
            return {"status": "success", "message": "Calibration loaded successfully"}
        except Exception as e:
            return {"error": f"Failed to load calibration: {str(e)}"}
    
    def ensure_connection(self):
        """Ensure robot is connected. Connect if not already connected."""
        if self.robot and self.robot.is_connected:
            return {"status": "success", "message": "Already connected"}
        
        # Load calibration first
        calib_result = self.load_calibration()
        if "error" in calib_result:
            return calib_result
        
        try:
            # Initialize the robot configuration
            config = SO101FollowerConfig(
                port=self.port,
                use_degrees=True,  # Use degrees for easier understanding
            )
            
            # Create robot instance
            self.robot = SO101Follower(config)
            
            # Connect to robot
            self.robot.connect(calibrate=False)  # Don't calibrate, use existing calibration
            
            # Apply calibration
            self.robot.bus.calibration = self.calibration
            
            return {"status": "success", "message": f"Connected to robot on {self.port}"}
            
        except Exception as e:
            return {"error": f"Failed to connect to robot: {str(e)}"}
    
    def connect(self):
        """Connect to the robot."""
        return self.ensure_connection()
    
    def disconnect(self):
        """Disconnect from the robot."""
        if not self.robot or not self.robot.is_connected:
            return {"status": "not_connected", "message": "Robot is not connected"}
        
        try:
            self.robot.disconnect()
            self.robot = None
            return {"status": "success", "message": "Robot disconnected successfully"}
        except Exception as e:
            return {"error": f"Failed to disconnect robot: {str(e)}"}
    
    def get_status(self):
        """Get the current status of the robot."""
        # Try to connect first to check actual status
        connection_result = self.ensure_connection()
        
        if "error" in connection_result:
            return {"status": "disconnected", "connected": False, "error": connection_result["error"]}
        
        try:
            # Try to read current position to verify connection
            current_pos = self.robot.get_observation()
            return {
                "status": "connected", 
                "connected": True,
                "current_position": {k: v for k, v in current_pos.items() if k.endswith('.pos')}
            }
        except Exception as e:
            return {"error": f"Robot connection error: {str(e)}", "connected": False}
    
    def move_to_position(self, positions):
        """Move robot to specified positions."""
        # Ensure connection first
        connection_result = self.ensure_connection()
        if "error" in connection_result:
            return {"error": f"Cannot connect to robot: {connection_result['error']}"}
        
        try:
            # Convert positions to the format expected by the robot
            action = {}
            for motor, pos in positions.items():
                if not motor.endswith('.pos'):
                    motor = f"{motor}.pos"
                action[motor] = float(pos)
            
            # Send the action to the robot
            result = self.robot.send_action(action)
            return {"status": "success", "message": "Movement command sent", "positions": result}
            
        except Exception as e:
            return {"error": f"Failed to move robot: {str(e)}"}
    
    def move_small_test(self):
        """Perform a small test movement."""
        # Ensure connection first
        connection_result = self.ensure_connection()
        if "error" in connection_result:
            return {"error": f"Cannot connect to robot: {connection_result['error']}"}
        
        try:
            # Get current position
            current_obs = self.robot.get_observation()
            current_pos = {k: v for k, v in current_obs.items() if k.endswith('.pos')}
            
            # Define a small movement (move shoulder_pan by 10 degrees)
            test_positions = current_pos.copy()
            shoulder_pan_current = test_positions.get('shoulder_pan.pos', 0)
            test_positions['shoulder_pan.pos'] = shoulder_pan_current + 10
            
            # Move to test position
            self.robot.send_action(test_positions)
            time.sleep(2)  # Wait for movement
            
            # Move back to original position
            self.robot.send_action(current_pos)
            
            return {"status": "success", "message": "Small test movement completed successfully"}
            
        except Exception as e:
            return {"error": f"Failed to perform test movement: {str(e)}"}

def main():
    parser = argparse.ArgumentParser(description='SO101 Robot Controller')
    parser.add_argument('command', choices=['connect', 'disconnect', 'status', 'move', 'test'],
                      help='Command to execute')
    parser.add_argument('--port', default='/dev/ttyACM0', help='Serial port for robot')
    parser.add_argument('--positions', type=str, help='JSON string of positions for move command')
    
    args = parser.parse_args()
    
    controller = SO101Controller(port=args.port)
    
    if args.command == 'connect':
        result = controller.connect()
    elif args.command == 'disconnect':
        result = controller.disconnect()
    elif args.command == 'status':
        result = controller.get_status()
    elif args.command == 'move':
        if not args.positions:
            result = {"error": "Positions required for move command"}
        else:
            try:
                positions = json.loads(args.positions)
                result = controller.move_to_position(positions)
            except json.JSONDecodeError:
                result = {"error": "Invalid JSON in positions argument"}
    elif args.command == 'test':
        result = controller.move_small_test()
    
    # Output result as JSON
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main() 