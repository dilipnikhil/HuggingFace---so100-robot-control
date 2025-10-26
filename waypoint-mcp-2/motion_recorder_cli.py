#!/usr/bin/env python3
"""
Motion Recorder CLI for SO100 Robot
Command-line interface for recording and playing back robot movements.
Designed to be called from Node-RED or other automation systems.
"""

import json
import time
import argparse
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Any
from so100_client import SO100Client


class MotionRecorderCLI:
    """Command-line interface for motion recording and playback."""
    
    def __init__(self, port: str = "/dev/ttyACM1"):
        """Initialize the motion recorder CLI."""
        self.port = port
        self.client = None
        self.recordings_dir = Path("recordings")
        self.recordings_dir.mkdir(exist_ok=True)
        self.state_file = self.recordings_dir / "recorder_state.json"
        
    def connect(self):
        """Connect to the robot."""
        try:
            self.client = SO100Client(port=self.port)
            return True
        except Exception as e:
            print(f"ERROR: Failed to connect to robot on {self.port}: {e}", file=sys.stderr)
            return False
    
    def disconnect(self):
        """Disconnect from the robot."""
        if self.client:
            self.client = None
    
    def get_state(self) -> Dict[str, Any]:
        """Get current recorder state."""
        if self.state_file.exists():
            try:
                with open(self.state_file, 'r') as f:
                    return json.load(f)
            except:
                pass
        return {"is_recording": False, "recording_name": "", "waypoints": []}
    
    def save_state(self, state: Dict[str, Any]):
        """Save recorder state."""
        try:
            with open(self.state_file, 'w') as f:
                json.dump(state, f, indent=2)
        except Exception as e:
            print(f"WARNING: Failed to save state: {e}", file=sys.stderr)
    
    def start_recording(self, name: Optional[str] = None) -> str:
        """Start recording robot motion."""
        if not self.connect():
            return "ERROR: Could not connect to robot"
        
        state = self.get_state()
        if state.get("is_recording", False):
            return "ERROR: Already recording. Stop current recording first."
        
        # Generate name if not provided
        if not name:
            name = f"motion_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Update state
        state = {
            "is_recording": True,
            "recording_name": name,
            "waypoints": [],
            "started_at": datetime.now().isoformat()
        }
        self.save_state(state)
        
        # Disable torque so user can move robot manually
        try:
            self.client.robot.bus.disable_torque()
            print(f"🔴 Recording '{name}' started. Robot torque disabled for manual movement.")
            return "SUCCESS"
        except Exception as e:
            state["is_recording"] = False
            self.save_state(state)
            return f"ERROR: Failed to disable torque: {e}"
        finally:
            self.disconnect()
    
    def record_waypoint(self) -> str:
        """Record current robot position as a waypoint."""
        state = self.get_state()
        if not state.get("is_recording", False):
            return "ERROR: Not currently recording. Start recording first."
        
        if not self.connect():
            return "ERROR: Could not connect to robot"
        
        try:
            # Read current joint positions
            joints = self.client.read_joints()
            
            waypoint = {
                "joints": joints,
                "timestamp": datetime.now().isoformat(),
                "index": len(state["waypoints"]) + 1
            }
            
            state["waypoints"].append(waypoint)
            self.save_state(state)
            
            print(f"📍 Waypoint {len(state['waypoints'])} recorded successfully")
            return "SUCCESS"
            
        except Exception as e:
            return f"ERROR: Failed to record waypoint: {e}"
        finally:
            self.disconnect()
    
    def stop_recording(self) -> str:
        """Stop recording and save the motion sequence."""
        state = self.get_state()
        if not state.get("is_recording", False):
            return "ERROR: Not currently recording."
        
        if len(state["waypoints"]) == 0:
            state["is_recording"] = False
            self.save_state(state)
            return "WARNING: Recording stopped with no waypoints recorded."
        
        # Save recording to file
        recording_data = {
            "name": state["recording_name"],
            "recorded_at": datetime.now().isoformat(),
            "started_at": state.get("started_at", ""),
            "waypoint_count": len(state["waypoints"]),
            "waypoints": state["waypoints"]
        }
        
        filename = self.recordings_dir / f"{state['recording_name']}.json"
        try:
            with open(filename, 'w') as f:
                json.dump(recording_data, f, indent=2)
            
            # Clear state
            self.save_state({"is_recording": False, "recording_name": "", "waypoints": []})
            
            print(f"🛑 Recording '{state['recording_name']}' stopped. {len(state['waypoints'])} waypoints saved")
            return "SUCCESS"
            
        except Exception as e:
            return f"ERROR: Failed to save recording: {e}"
    
    def play_recording(self, name: str, steps: int = 50, timestep: float = 0.02) -> str:
        """Play back a recorded motion sequence."""
        filename = self.recordings_dir / f"{name}.json"
        if not filename.exists():
            return f"ERROR: Recording '{name}' not found"
        
        if not self.connect():
            return "ERROR: Could not connect to robot"
        
        try:
            # Load recording
            with open(filename, 'r') as f:
                recording_data = json.load(f)
            
            waypoints = [wp["joints"] for wp in recording_data["waypoints"]]
            
            if len(waypoints) == 0:
                return "ERROR: Recording contains no waypoints."
            
            # Enable torque for motion
            self.client.robot.bus.enable_torque()
            time.sleep(0.5)  # Allow torque to stabilize
            
            if len(waypoints) == 1:
                # Single waypoint - move to position
                self.client.write_joints(waypoints[0])
                print(f"✅ Moved to single waypoint in recording '{name}'")
                return "SUCCESS"
            
            # Multiple waypoints - interpolate between them
            total_time = 0
            for i in range(len(waypoints) - 1):
                start_wp = waypoints[i]
                end_wp = waypoints[i + 1]
                
                self.client.interpolate_waypoint(start_wp, end_wp, steps=steps, timestep=timestep)
                
                segment_time = steps * timestep
                total_time += segment_time
            
            print(f"🎉 Recording '{name}' played successfully ({len(waypoints)} waypoints, {total_time:.2f}s)")
            return "SUCCESS"
            
        except Exception as e:
            return f"ERROR: Failed to play recording '{name}': {e}"
        finally:
            self.disconnect()
    
    def list_recordings(self) -> str:
        """List all available recordings."""
        recordings = []
        
        for json_file in self.recordings_dir.glob("*.json"):
            if json_file.name == "recorder_state.json":
                continue  # Skip state file
                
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
                print(f"WARNING: Error reading {json_file}: {e}", file=sys.stderr)
        
        recordings.sort(key=lambda x: x["recorded_at"], reverse=True)
        
        if not recordings:
            print("📁 No recordings found")
            return "SUCCESS"
        
        print(f"📁 Found {len(recordings)} recordings:")
        for rec in recordings:
            print(f"  • {rec['name']} ({rec['waypoint_count']} waypoints)")
        
        return "SUCCESS"
    
    def delete_recording(self, name: str) -> str:
        """Delete a recording."""
        filename = self.recordings_dir / f"{name}.json"
        
        if not filename.exists():
            return f"ERROR: Recording '{name}' not found"
        
        try:
            filename.unlink()
            print(f"🗑️ Recording '{name}' deleted successfully")
            return "SUCCESS"
        except Exception as e:
            return f"ERROR: Failed to delete recording '{name}': {e}"
    
    def get_recording_status(self) -> str:
        """Get current recording status."""
        state = self.get_state()
        
        if state.get("is_recording", False):
            waypoint_count = len(state.get("waypoints", []))
            recording_name = state.get("recording_name", "Unknown")
            started_at = state.get("started_at", "Unknown")
            
            print(f"🔴 Currently recording '{recording_name}' (started: {started_at})")
            print(f"📍 {waypoint_count} waypoints recorded")
        else:
            print("⚪ Not currently recording")
        
        return "SUCCESS"


def main():
    """Main CLI function."""
    parser = argparse.ArgumentParser(
        description='Motion Recorder CLI for SO100 Robot',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Commands:
  start_recording [--name NAME]  Start recording motion
  record_waypoint               Record current position as waypoint
  stop_recording               Stop recording and save
  play_recording --name NAME   Play back a recording
  list_recordings              List all recordings
  delete_recording --name NAME Delete a recording
  status                      Show recording status

Examples:
  python motion_recorder_cli.py start_recording --name "pick_and_place"
  python motion_recorder_cli.py record_waypoint
  python motion_recorder_cli.py stop_recording
  python motion_recorder_cli.py play_recording --name "pick_and_place"
        """
    )
    
    parser.add_argument('command', 
                       choices=['start_recording', 'record_waypoint', 'stop_recording', 
                               'play_recording', 'list_recordings', 'delete_recording', 'status'],
                       help='Command to execute')
    
    parser.add_argument('--name', type=str,
                       help='Recording name (for start_recording, play_recording, delete_recording)')
    
    parser.add_argument('--port', default='/dev/ttyACM1',
                       help='Serial port for robot connection (default: /dev/ttyACM1)')
    
    parser.add_argument('--steps', type=int, default=50,
                       help='Number of interpolation steps for playback (default: 50)')
    
    parser.add_argument('--timestep', type=float, default=0.02,
                       help='Time between interpolation steps in seconds (default: 0.02)')
    
    args = parser.parse_args()
    
    # Create recorder instance
    recorder = MotionRecorderCLI(port=args.port)
    
    try:
        if args.command == 'start_recording':
            result = recorder.start_recording(args.name)
        elif args.command == 'record_waypoint':
            result = recorder.record_waypoint()
        elif args.command == 'stop_recording':
            result = recorder.stop_recording()
        elif args.command == 'play_recording':
            if not args.name:
                print("ERROR: --name required for play_recording command", file=sys.stderr)
                sys.exit(1)
            result = recorder.play_recording(args.name, args.steps, args.timestep)
        elif args.command == 'list_recordings':
            result = recorder.list_recordings()
        elif args.command == 'delete_recording':
            if not args.name:
                print("ERROR: --name required for delete_recording command", file=sys.stderr)
                sys.exit(1)
            result = recorder.delete_recording(args.name)
        elif args.command == 'status':
            result = recorder.get_recording_status()
        
        # Exit with appropriate code
        if result.startswith("SUCCESS"):
            sys.exit(0)
        elif result.startswith("WARNING"):
            sys.exit(0)  # Warnings are not fatal
        else:
            print(result, file=sys.stderr)
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\nInterrupted by user", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"ERROR: Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main() 