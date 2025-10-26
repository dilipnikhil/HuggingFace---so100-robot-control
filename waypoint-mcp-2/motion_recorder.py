#!/usr/bin/env python3
"""
Motion Recorder for SO100 Robot
Allows recording and playback of robot movements with simple button interface.
"""

import json
import time
import threading
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Any
from so100_client import SO100Client


class MotionRecorder:
    """Records and plays back robot motion sequences."""
    
    def __init__(self, port: str = "/dev/ttyACM1"):
        """Initialize the motion recorder."""
        self.port = port
        self.client = None
        self.is_recording = False
        self.recorded_waypoints = []
        self.recording_thread = None
        self.recordings_dir = Path("recordings")
        self.recordings_dir.mkdir(exist_ok=True)
        
    def connect(self):
        """Connect to the robot."""
        try:
            self.client = SO100Client(port=self.port)
            print(f"✅ Connected to SO100 robot on {self.port}")
            return True
        except Exception as e:
            print(f"❌ Failed to connect to robot: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from the robot."""
        if self.client:
            self.client = None
            print("🔌 Disconnected from robot")
    
    def start_recording(self, name: Optional[str] = None) -> str:
        """
        Start recording robot motion.
        
        Args:
            name: Optional name for the recording
            
        Returns:
            Status message
        """
        if not self.client:
            return "❌ Robot not connected. Call connect() first."
        
        if self.is_recording:
            return "⚠️ Already recording. Stop current recording first."
        
        # Generate name if not provided
        if not name:
            name = f"motion_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        self.recording_name = name
        self.recorded_waypoints = []
        self.is_recording = True
        
        # Disable torque so user can move robot manually
        self.client.robot.bus.disable_torque()
        
        print(f"🔴 Recording started: {name}")
        print("📝 Move the robot manually to desired positions")
        print("🎯 Press SPACE to record waypoints, ENTER to stop recording")
        
        return f"🔴 Recording '{name}' started. Robot torque disabled for manual movement."
    
    def record_waypoint(self) -> str:
        """
        Record current robot position as a waypoint.
        
        Returns:
            Status message
        """
        if not self.is_recording:
            return "❌ Not currently recording. Start recording first."
        
        if not self.client:
            return "❌ Robot not connected."
        
        try:
            # Read current joint positions
            joints = self.client.read_joints()
            
            waypoint = {
                "joints": joints,
                "timestamp": datetime.now().isoformat(),
                "index": len(self.recorded_waypoints) + 1
            }
            
            self.recorded_waypoints.append(waypoint)
            
            print(f"📍 Waypoint {len(self.recorded_waypoints)} recorded: {joints}")
            return f"📍 Waypoint {len(self.recorded_waypoints)} recorded successfully"
            
        except Exception as e:
            return f"❌ Failed to record waypoint: {e}"
    
    def stop_recording(self) -> str:
        """
        Stop recording and save the motion sequence.
        
        Returns:
            Status message with save information
        """
        if not self.is_recording:
            return "❌ Not currently recording."
        
        self.is_recording = False
        
        if len(self.recorded_waypoints) == 0:
            return "⚠️ Recording stopped with no waypoints recorded."
        
        # Save recording to file
        recording_data = {
            "name": self.recording_name,
            "recorded_at": datetime.now().isoformat(),
            "waypoint_count": len(self.recorded_waypoints),
            "waypoints": self.recorded_waypoints
        }
        
        filename = self.recordings_dir / f"{self.recording_name}.json"
        try:
            with open(filename, 'w') as f:
                json.dump(recording_data, f, indent=2)
            
            print(f"🛑 Recording stopped: {len(self.recorded_waypoints)} waypoints")
            print(f"💾 Saved to: {filename}")
            
            return f"🛑 Recording '{self.recording_name}' stopped. {len(self.recorded_waypoints)} waypoints saved to {filename}"
            
        except Exception as e:
            return f"❌ Failed to save recording: {e}"
    
    def play_recording(self, name: str, steps: int = 50, timestep: float = 0.02) -> str:
        """
        Play back a recorded motion sequence.
        
        Args:
            name: Name of the recording to play (without .json extension)
            steps: Number of interpolation steps between waypoints
            timestep: Time between interpolation steps
            
        Returns:
            Status message
        """
        if not self.client:
            return "❌ Robot not connected. Call connect() first."
        
        if self.is_recording:
            return "❌ Cannot play recording while recording is active."
        
        filename = self.recordings_dir / f"{name}.json"
        if not filename.exists():
            return f"❌ Recording '{name}' not found at {filename}"
        
        try:
            # Load recording
            with open(filename, 'r') as f:
                recording_data = json.load(f)
            
            waypoints = [wp["joints"] for wp in recording_data["waypoints"]]
            
            if len(waypoints) == 0:
                return "❌ Recording contains no waypoints."
            
            # Enable torque for motion
            self.client.robot.bus.enable_torque()
            time.sleep(0.5)  # Allow torque to stabilize
            
            print(f"▶️ Playing recording: {name}")
            print(f"🎯 {len(waypoints)} waypoints, {steps} steps, {timestep}s timestep")
            
            if len(waypoints) == 1:
                # Single waypoint - move to position
                self.client.write_joints(waypoints[0])
                return f"✅ Moved to single waypoint in recording '{name}'"
            
            # Multiple waypoints - interpolate between them
            total_time = 0
            for i in range(len(waypoints) - 1):
                start_wp = waypoints[i]
                end_wp = waypoints[i + 1]
                
                print(f"🎬 Playing segment {i+1}/{len(waypoints)-1}")
                self.client.interpolate_waypoint(start_wp, end_wp, steps=steps, timestep=timestep)
                
                segment_time = steps * timestep
                total_time += segment_time
            
            print(f"🎉 Recording '{name}' playback completed in {total_time:.2f}s")
            return f"🎉 Recording '{name}' played successfully ({len(waypoints)} waypoints, {total_time:.2f}s)"
            
        except Exception as e:
            return f"❌ Failed to play recording '{name}': {e}"
    
    def list_recordings(self) -> List[Dict[str, Any]]:
        """
        List all available recordings.
        
        Returns:
            List of recording information dictionaries
        """
        recordings = []
        
        for json_file in self.recordings_dir.glob("*.json"):
            try:
                with open(json_file, 'r') as f:
                    data = json.load(f)
                
                recordings.append({
                    "name": data.get("name", json_file.stem),
                    "filename": json_file.name,
                    "recorded_at": data.get("recorded_at", "Unknown"),
                    "waypoint_count": data.get("waypoint_count", len(data.get("waypoints", []))),
                    "file_path": str(json_file)
                })
                
            except Exception as e:
                print(f"⚠️ Error reading {json_file}: {e}")
        
        return sorted(recordings, key=lambda x: x["recorded_at"], reverse=True)
    
    def delete_recording(self, name: str) -> str:
        """
        Delete a recording.
        
        Args:
            name: Name of the recording to delete
            
        Returns:
            Status message
        """
        filename = self.recordings_dir / f"{name}.json"
        
        if not filename.exists():
            return f"❌ Recording '{name}' not found."
        
        try:
            filename.unlink()
            return f"🗑️ Recording '{name}' deleted successfully."
        except Exception as e:
            return f"❌ Failed to delete recording '{name}': {e}"
    
    def get_recording_info(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about a recording.
        
        Args:
            name: Name of the recording
            
        Returns:
            Recording information or None if not found
        """
        filename = self.recordings_dir / f"{name}.json"
        
        if not filename.exists():
            return None
        
        try:
            with open(filename, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"❌ Error reading recording '{name}': {e}")
            return None


def main():
    """Main function for interactive recording session."""
    print("🤖 SO100 Motion Recorder")
    print("=" * 40)
    
    recorder = MotionRecorder()
    
    # Connect to robot
    if not recorder.connect():
        return
    
    try:
        while True:
            print("\n📋 Motion Recorder Menu:")
            print("1. Start new recording")
            print("2. Record waypoint (during recording)")
            print("3. Stop recording")
            print("4. Play recording")
            print("5. List recordings")
            print("6. Delete recording")
            print("7. Exit")
            
            choice = input("\nEnter your choice (1-7): ").strip()
            
            if choice == "1":
                name = input("Recording name (optional): ").strip() or None
                result = recorder.start_recording(name)
                print(result)
                
            elif choice == "2":
                result = recorder.record_waypoint()
                print(result)
                
            elif choice == "3":
                result = recorder.stop_recording()
                print(result)
                
            elif choice == "4":
                recordings = recorder.list_recordings()
                if not recordings:
                    print("❌ No recordings available.")
                    continue
                
                print("\nAvailable recordings:")
                for i, rec in enumerate(recordings, 1):
                    print(f"{i}. {rec['name']} ({rec['waypoint_count']} waypoints)")
                
                try:
                    choice_idx = int(input("Select recording number: ")) - 1
                    if 0 <= choice_idx < len(recordings):
                        name = recordings[choice_idx]['name']
                        result = recorder.play_recording(name)
                        print(result)
                    else:
                        print("❌ Invalid selection.")
                except ValueError:
                    print("❌ Please enter a valid number.")
                
            elif choice == "5":
                recordings = recorder.list_recordings()
                if not recordings:
                    print("📁 No recordings found.")
                else:
                    print(f"\n📁 Found {len(recordings)} recordings:")
                    for rec in recordings:
                        print(f"  • {rec['name']} - {rec['waypoint_count']} waypoints ({rec['recorded_at']})")
                
            elif choice == "6":
                recordings = recorder.list_recordings()
                if not recordings:
                    print("❌ No recordings to delete.")
                    continue
                
                print("\nRecordings:")
                for i, rec in enumerate(recordings, 1):
                    print(f"{i}. {rec['name']}")
                
                try:
                    choice_idx = int(input("Select recording to delete: ")) - 1
                    if 0 <= choice_idx < len(recordings):
                        name = recordings[choice_idx]['name']
                        confirm = input(f"Delete '{name}'? (y/N): ").strip().lower()
                        if confirm == 'y':
                            result = recorder.delete_recording(name)
                            print(result)
                    else:
                        print("❌ Invalid selection.")
                except ValueError:
                    print("❌ Please enter a valid number.")
                
            elif choice == "7":
                break
                
            else:
                print("❌ Invalid choice. Please enter 1-7.")
    
    except KeyboardInterrupt:
        print("\n🛑 Interrupted by user")
    
    finally:
        recorder.disconnect()
        print("👋 Goodbye!")


if __name__ == "__main__":
    main() 