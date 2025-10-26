#!/usr/bin/env python3

import time
import threading
import os
import json
import argparse
import sys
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

class NonInteractiveMotionRecorder:
    def __init__(self, robot, speed=0.2):
        self.robot = robot
        self.recorded_positions = []
        self.recording = False
        self.motors = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper"]
        self.recording_thread = None
        self.speed = speed
        self.should_stop = False
    
    def _recording_loop(self):
        """Internal recording loop that runs in a separate thread."""
        while self.recording and not self.should_stop:
            try:
                # Get current position
                current_pos = self.robot.get_observation()
                self.recorded_positions.append(current_pos)
                time.sleep(0.1)  # Record at 10Hz
            except Exception as e:
                print(f"Error during recording: {e}")
                break
    
    def start_recording(self, duration_seconds=60):
        """Start recording robot positions for a specified duration."""
        print(f"Starting motion recording for {duration_seconds} seconds...")
        print("Move the robot manually while recording is active.")
        
        # Disable torque to allow manual movement
        print("Disabling motor torque...")
        self.robot.bus.disable_torque()
        
        self.recording = True
        self.should_stop = False
        self.recorded_positions = []
        
        # Record initial position
        initial_pos = self.robot.get_observation()
        self.recorded_positions.append(initial_pos)
        
        # Start recording in a separate thread
        self.recording_thread = threading.Thread(target=self._recording_loop)
        self.recording_thread.start()
        
        # Wait for the specified duration or until interrupted
        start_time = time.time()
        try:
            while time.time() - start_time < duration_seconds and self.recording:
                time.sleep(1)
                remaining = duration_seconds - (time.time() - start_time)
                print(f"Recording... {remaining:.0f}s remaining")
        except KeyboardInterrupt:
            print("\nRecording interrupted by user")
        
        self.stop_recording()
    
    def stop_recording(self):
        """Stop recording robot positions."""
        self.recording = False
        self.should_stop = True
        if self.recording_thread:
            self.recording_thread.join()
        # Re-enable torque after recording
        print("Re-enabling motor torque...")
        self.robot.bus.enable_torque()
        print(f"Recorded {len(self.recorded_positions)} positions")
    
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
    
    def replay_motion(self, num_replays=1):
        """Replay the recorded motion."""
        if not self.recorded_positions:
            print("No motion to replay!")
            return False
        
        print(f"Replaying motion {num_replays} times...")
        
        for replay in range(num_replays):
            if num_replays > 1:
                print(f"Replay {replay + 1}/{num_replays}")
            
            # Move through each recorded position
            for i, position in enumerate(self.recorded_positions):
                print(f"Position {i+1}/{len(self.recorded_positions)}")
                self.robot.send_action(position)
                time.sleep(self.speed)
            
            # Wait between replays
            if replay < num_replays - 1:
                print("Waiting 2 seconds before next replay...")
                time.sleep(2)
        
        print("Replay complete!")
        return True

def list_saved_motions():
    """List all saved motions in the motion_capture directory."""
    if not os.path.exists("motion_capture"):
        print("No motion_capture directory found.")
        return []
    
    motions = [f for f in os.listdir("motion_capture") if f.endswith('.json')]
    if not motions:
        print("No saved motions found.")
    else:
        print("Available motions:")
        for i, motion in enumerate(motions, 1):
            print(f"{i}. {motion}")
    return motions

def main():
    parser = argparse.ArgumentParser(description='Non-interactive robot motion control for Node-RED')
    parser.add_argument('--action', choices=['record', 'replay', 'list', 'load-replay'], 
                      required=True, help='Action to perform')
    parser.add_argument('--duration', type=int, default=30,
                      help='Recording duration in seconds (default: 30)')
    parser.add_argument('--speed', type=float, default=0.2,
                      help='Replay speed in seconds between positions (default: 0.2)')
    parser.add_argument('--file', type=str,
                      help='Motion file to load/save')
    parser.add_argument('--replays', type=int, default=1,
                      help='Number of times to replay motion (default: 1)')
    parser.add_argument('--port', type=str, default="/dev/ttyACM0",
                      help='Robot serial port (default: /dev/ttyACM0)')
    
    args = parser.parse_args()

    # Handle list action without robot connection
    if args.action == 'list':
        list_saved_motions()
        return

    # Load calibration
    try:
        calibration = load_calibration()
    except Exception as e:
        print(f"Error loading calibration: {e}")
        sys.exit(1)

    # Initialize the robot configuration
    config = SO101FollowerConfig(
        port=args.port,
        use_degrees=True,
    )
    
    # Create and connect to the robot
    robot = SO101Follower(config)
    print(f"Connecting to robot on {args.port}...")
    
    try:
        robot.connect(calibrate=False)
        robot.bus.calibration = calibration
        
        # Create motion recorder
        recorder = NonInteractiveMotionRecorder(robot, speed=args.speed)
        
        if args.action == 'record':
            # Record motion
            recorder.start_recording(duration_seconds=args.duration)
            
            # Save with specified filename or auto-generate
            filename = args.file or "auto_recorded"
            recorder.save_motion(filename)
            
        elif args.action == 'replay':
            # Load most recent recording or specified file
            filename = args.file or "motion_capture/auto_recorded.json"
            if recorder.load_motion(filename):
                recorder.replay_motion(num_replays=args.replays)
            else:
                print("Failed to load motion file")
                sys.exit(1)
                
        elif args.action == 'load-replay':
            # Load and replay specified file
            if not args.file:
                print("--file parameter required for load-replay action")
                sys.exit(1)
                
            if recorder.load_motion(args.file):
                recorder.replay_motion(num_replays=args.replays)
            else:
                print("Failed to load motion file")
                sys.exit(1)
        
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)
    finally:
        # Disconnect the robot
        print("Disconnecting robot...")
        robot.disconnect()

if __name__ == "__main__":
    main() 