#!/usr/bin/env python

import time
import threading
import os
import json
import argparse
from datetime import datetime
from lerobot.common.robots.so101_follower import SO101Follower, SO101FollowerConfig
from lerobot.common.motors import MotorCalibration

def load_calibration():
    calibration_path = '/root/.cache/huggingface/lerobot/calibration/robots/so101_follower/my_robot_arm.json'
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
    return calibration

def print_position(position, label="Position"):
    """Print position in a readable format"""
    print(f"\n{label}:")
    print(f"Full observation keys: {list(position.keys())}")
    print(f"Full observation: {position}")
    for key, value in position.items():
        if 'position' in key.lower():
            print(f"  {key}: {value:.2f}")
        else:
            print(f"  {key}: {value}")

def test_basic_movement(robot):
    """Test basic robot movement with detailed feedback"""
    print("\n=== BASIC MOVEMENT TEST ===")
    
    try:
        # Get current position
        current_pos = robot.get_observation()
        print_position(current_pos, "Current Position")
        
        # Create a small test movement (move first joint by 5 degrees)
        test_pos = current_pos.copy()
        
        # Find any numeric keys that might represent positions
        numeric_keys = []
        for key, value in test_pos.items():
            if isinstance(value, (int, float)):
                numeric_keys.append(key)
        
        print(f"\nNumeric keys found: {numeric_keys}")
        
        if numeric_keys:
            first_key = numeric_keys[0]
            original_value = test_pos[first_key]
            test_pos[first_key] = original_value + 5.0  # Move by 5 units
            
            print(f"\nTesting movement of {first_key}")
            print(f"Original: {original_value:.2f} -> Target: {test_pos[first_key]:.2f}")
            
            # Send the test movement
            print("Sending movement command...")
            robot.send_action(test_pos)
            
            # Wait and check if position changed
            time.sleep(3)
            new_pos = robot.get_observation()
            new_value = new_pos[first_key]
            
            print(f"Result: {new_value:.2f}")
            print(f"Movement: {abs(new_value - original_value):.2f} units")
            
            if abs(new_value - original_value) > 0.5:
                print("✅ Robot moved successfully!")
            else:
                print("❌ Robot did not move significantly")
                print("This could mean:")
                print("  - Robot is moving but very slowly")
                print("  - Robot joints are mechanically stuck")
                print("  - Wrong key is being modified")
            
            # Move back to original position
            print("\nMoving back to original position...")
            robot.send_action(current_pos)
            time.sleep(3)
            
        else:
            print("❌ No numeric keys found in observation")
            
    except Exception as e:
        print(f"❌ Error during movement test: {e}")
        import traceback
        traceback.print_exc()

def test_replay_with_details(robot, motion_file, speed=0.5):
    """Replay motion with detailed position feedback"""
    print(f"\n=== DETAILED REPLAY TEST ===")
    
    try:
        # Load motion
        with open(motion_file, 'r') as f:
            positions = json.load(f)
        
        print(f"Loaded {len(positions)} positions from {motion_file}")
        
        if len(positions) < 2:
            print("❌ Not enough positions to test")
            return
        
        # Show first and last positions
        print_position(positions[0], "First Position")
        print_position(positions[-1], "Last Position")
        
        # Get current position
        current_pos = robot.get_observation()
        print_position(current_pos, "Current Robot Position")
        
        # Move to first position
        print("\n1. Moving to first position...")
        robot.send_action(positions[0])
        time.sleep(2)
        
        # Check if we reached it
        new_pos = robot.get_observation()
        print_position(new_pos, "Position after moving to start")
        
        # Move to middle position
        middle_idx = len(positions) // 2
        print(f"\n2. Moving to middle position (#{middle_idx})...")
        robot.send_action(positions[middle_idx])
        time.sleep(2)
        
        # Check position
        new_pos = robot.get_observation()
        print_position(new_pos, "Position after moving to middle")
        
        # Move to last position
        print(f"\n3. Moving to last position...")
        robot.send_action(positions[-1])
        time.sleep(2)
        
        # Check final position
        new_pos = robot.get_observation()
        print_position(new_pos, "Final position")
        
        print("\n✅ Detailed replay test complete!")
        
    except Exception as e:
        print(f"❌ Error during detailed replay: {e}")

def main():
    parser = argparse.ArgumentParser(description='Debug robot movement issues')
    parser.add_argument('--test-basic', action='store_true', help='Test basic movement')
    parser.add_argument('--test-replay', type=str, help='Test replay with detailed feedback')
    parser.add_argument('--speed', type=float, default=0.5, help='Movement speed')
    args = parser.parse_args()

    # Load calibration
    try:
        calibration = load_calibration()
        print("✅ Calibration loaded successfully")
    except Exception as e:
        print(f"❌ Failed to load calibration: {e}")
        return

    # Initialize robot
    config = SO101FollowerConfig(
        port="/dev/ttyACM0",
        use_degrees=True,
    )
    
    robot = SO101Follower(config)
    
    try:
        print("Connecting to robot...")
        robot.connect(calibrate=False)
        robot.bus.calibration = calibration
        print("✅ Robot connected successfully")
        
        # Get initial status
        try:
            current_pos = robot.get_observation()
            print("✅ Robot communication working")
            print_position(current_pos, "Initial Robot Position")
        except Exception as e:
            print(f"❌ Failed to get robot position: {e}")
            return
        
        if args.test_basic:
            test_basic_movement(robot)
        elif args.test_replay:
            test_replay_with_details(robot, args.test_replay, args.speed)
        else:
            print("\nChoose a test:")
            print("--test-basic: Test basic movement")
            print("--test-replay motion_file.json: Test detailed replay")
            
    except Exception as e:
        print(f"❌ Failed to connect to robot: {e}")
    finally:
        try:
            print("\nDisconnecting robot...")
            robot.disconnect()
            print("✅ Robot disconnected")
        except Exception as e:
            print(f"⚠️  Warning during disconnect: {e}")

if __name__ == "__main__":
    main() 