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

class MotionRecorder:
    def __init__(self, robot, speed=0.2):
        self.robot = robot
        self.recorded_positions = []
        self.recording = False
        self.motors = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper"]
        self.recording_thread = None
        self.speed = speed  # Time between positions in seconds
    
    def _recording_loop(self):
        """Internal recording loop that runs in a separate thread."""
        while self.recording:
            try:
                # Get current position
                current_pos = self.robot.get_observation()
                self.recorded_positions.append(current_pos)
                time.sleep(0.1)  # Record at 10Hz
            except Exception as e:
                print(f"Error during recording: {e}")
                break
    
    def start_recording(self):
        """Start recording robot positions."""
        print("\nStarting motion recording...")
        print("Move the robot to create your motion.")
        print("Press Enter when you want to stop recording...")
        
        # Disable torque to allow manual movement
        print("Disabling motor torque...")
        self.robot.bus.disable_torque()
        
        self.recording = True
        self.recorded_positions = []
        
        # Record initial position
        initial_pos = self.robot.get_observation()
        self.recorded_positions.append(initial_pos)
        
        # Start recording in a separate thread
        self.recording_thread = threading.Thread(target=self._recording_loop)
        self.recording_thread.start()
    
    def stop_recording(self):
        """Stop recording robot positions."""
        self.recording = False
        if self.recording_thread:
            self.recording_thread.join()
        # Re-enable torque after recording
        print("Re-enabling motor torque...")
        self.robot.bus.enable_torque()
        print(f"\nRecorded {len(self.recorded_positions)} positions")
    
    def save_motion(self, filename=None):
        """Save the recorded motion to a file."""
        if not self.recorded_positions:
            print("No motion recorded to save!")
            return None
        
        # Create motion_capture directory if it doesn't exist
        os.makedirs("motion_capture", exist_ok=True)
        
        # Generate filename if not provided
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"motion_capture/motion_{timestamp}.json"
        elif not filename.endswith('.json'):
            filename += '.json'
        
        # Ensure the filename is in the motion_capture directory
        if not filename.startswith('motion_capture/'):
            filename = os.path.join('motion_capture', filename)
        
        # Save the motion
        with open(filename, 'w') as f:
            json.dump(self.recorded_positions, f)
        print(f"Motion saved to {filename}")
        return filename
    
    def load_motion(self, filename):
        """Load a motion from a file."""
        try:
            with open(filename, 'r') as f:
                self.recorded_positions = json.load(f)
            print(f"Loaded motion from {filename}")
            print(f"Motion contains {len(self.recorded_positions)} positions")
            return True
        except Exception as e:
            print(f"Error loading motion: {e}")
            return False
    
    def replay_motion(self, num_replays=2):
        """Replay the recorded motion."""
        if not self.recorded_positions:
            print("No motion to replay!")
            return
        
        print(f"\nReplaying motion {num_replays} times...")
        
        for replay in range(num_replays):
            print(f"\nReplay {replay + 1}/{num_replays}")
            
            # Move through each recorded position
            for i, position in enumerate(self.recorded_positions):
                print(f"Position {i+1}/{len(self.recorded_positions)}", end='\r')
                self.robot.send_action(position)
                time.sleep(self.speed)  # Use configured speed
            
            # Wait between replays
            if replay < num_replays - 1:
                print("\nWaiting 2 seconds before next replay...")
                time.sleep(2)
        
        print("\nReplay complete!")

def list_saved_motions():
    """List all saved motions in the motion_capture directory."""
    if not os.path.exists("motion_capture"):
        print("No motion_capture directory found.")
        return []
    
    motions = [f for f in os.listdir("motion_capture") if f.endswith('.json')]
    if not motions:
        print("No saved motions found.")
    else:
        print("\nAvailable motions:")
        for i, motion in enumerate(motions, 1):
            print(f"{i}. {motion}")
    return motions

def main():
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Record and replay robot motions')
    parser.add_argument('--speed', type=float, default=0.2,
                      help='Speed of motion replay (seconds between positions)')
    parser.add_argument('--load', type=str,
                      help='Load a saved motion file')
    parser.add_argument('--list', action='store_true',
                      help='List all saved motions')
    parser.add_argument('--name', type=str,
                      help='Name for the recorded motion file')
    args = parser.parse_args()

    # Load calibration
    calibration = load_calibration()

    # Initialize the robot configuration
    config = SO101FollowerConfig(
        port="/dev/ttyACM0",  # Your robot's port
        use_degrees=True,     # Use degrees for easier understanding
    )
    
    # Create and connect to the robot
    robot = SO101Follower(config)
    print("Connecting to robot...")
    robot.connect(calibrate=False)  # Don't calibrate, use existing calibration
    
    # Apply calibration
    robot.bus.calibration = calibration
    
    try:
        # Create motion recorder with specified speed
        recorder = MotionRecorder(robot, speed=args.speed)
        
        # List available motions if requested
        if args.list:
            list_saved_motions()
            return
        
        # Load motion if specified
        if args.load:
            if recorder.load_motion(args.load):
                print("\nReady to replay loaded motion!")
                print("The motion will be replayed twice.")
                input("Press Enter to start replay...")
                recorder.replay_motion(num_replays=2)
            return
        
        # Start recording
        print("\nReady to record motion!")
        print("1. Move the robot to create your motion")
        print("2. Press Enter when done")
        input("Press Enter to start recording...")
        
        # Record motion
        recorder.start_recording()
        input("Press Enter to stop recording...")
        recorder.stop_recording()
        
        # Save the motion if name is provided or ask user
        if args.name:
            recorder.save_motion(args.name)
        else:
            save = input("\nWould you like to save this motion? (y/n): ").lower()
            if save == 'y':
                filename = input("Enter filename (or press Enter for auto-generated name): ").strip()
                if not filename:
                    filename = None
                recorder.save_motion(filename)
        
        # Replay motion
        print("\nReady to replay motion!")
        print("The motion will be replayed twice.")
        input("Press Enter to start replay...")
        recorder.replay_motion(num_replays=2)
        
    finally:
        # Disconnect the robot
        print("\nDisconnecting robot...")
        robot.disconnect()

if __name__ == "__main__":
    main() 


#python test_movement.py --load motion_capture/test.json --speed 0.2