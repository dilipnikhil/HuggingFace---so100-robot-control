"""
Waypoint Controller for SO100 Robot
Wraps the waypoint functionality from the existing scripts for MCP use.
"""

import json
import os
import sys
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
from pathlib import Path

# Add the parent directory to the path to import so100_client
sys.path.append(str(Path(__file__).parent.parent.parent.parent))

try:
    from so100_client import SO100Client
except ImportError:
    # Fallback for when SO100Client is not available
    SO100Client = None


class WaypointController:
    """Controller for managing SO100 robot waypoints via MCP."""
    
    def __init__(self, port: str = "/dev/ttyACM1"):
        """Initialize the waypoint controller."""
        self.port = port
        self.client = None
        self._connected = False
        
        # Joint limits for SO100 robot (typical ranges in radians)
        # These should be adjusted based on actual robot specifications  
        import math
        self.joint_limits = {
            "shoulder_pan": {"min": -math.pi, "max": math.pi},
            "shoulder_lift": {"min": -math.pi/2, "max": math.pi/2},
            "elbow_flex": {"min": -math.pi, "max": math.pi},
            "wrist_flex": {"min": -math.pi, "max": math.pi},
            "wrist_roll": {"min": -math.pi, "max": math.pi},
            "gripper": {"min": -math.pi, "max": math.pi}
        }
      
    def connect(self) -> bool:
        """Connect to the SO100 robot."""
        if SO100Client is None:
            raise RuntimeError("SO100Client not available. Please ensure so100_client.py is accessible.")
        
        try:
            self.client = SO100Client(port=self.port)
            self._connected = True
            return True
        except Exception as e:
            self._connected = False
            raise RuntimeError(f"Failed to connect to SO100 on port {self.port}: {e}")
    
    def disconnect(self):
        """Disconnect from the SO100 robot."""
        if self.client:
            self.client = None
        self._connected = False
    
    def ensure_connected(self):
        """Ensure robot is connected, connect if not."""
        if not self._connected:
            self.connect()
    
    def read_waypoint(self, name: Optional[str] = None) -> Dict[str, Any]:
        """
        Read the current joint positions as a waypoint.
        
        Args:
            name: Optional name for the waypoint
            
        Returns:
            Dictionary containing waypoint data
        """
        self.ensure_connected()
        
        try:
            joints = self.client.read_joints()
            waypoint = {
                "timestamp": datetime.now().isoformat(),
                "joints": joints,
                "type": "joint_positions"
            }
            if name:
                waypoint["name"] = name
            else:
                waypoint["name"] = f"waypoint_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            return waypoint
            
        except Exception as e:
            raise RuntimeError(f"Failed to read waypoint: {e}")
    
    def play_waypoint(self, waypoint_data: Union[str, Dict, List], steps: int = 50, timestep: float = 0.02) -> str:
        """
        Play waypoint(s) on the robot.
        
        Args:
            waypoint_data: Can be:
                - Filename (str) to load waypoints from JSON file
                - Single waypoint dict with 'joints' key
                - List of waypoint dicts
                - List of joint positions
            steps: Number of interpolation steps between waypoints (default: 50)
                  Higher values = smoother motion, longer execution time
            timestep: Time between interpolation steps in seconds (default: 0.02)
                     Lower values = faster motion, higher update rate
                
        Returns:
            Status message
        """
        self.ensure_connected()
        
        try:
            # Parse waypoint data
            if isinstance(waypoint_data, str):
                # Load from file
                waypoints = self._load_waypoints_from_file(waypoint_data)
            elif isinstance(waypoint_data, dict):
                # Single waypoint dict
                if "joints" in waypoint_data:
                    waypoints = [waypoint_data["joints"]]
                else:
                    raise ValueError("Waypoint dict must contain 'joints' key")
            elif isinstance(waypoint_data, list):
                # Could be list of waypoints or list of joint positions
                if len(waypoint_data) > 0:
                    if isinstance(waypoint_data[0], dict):
                        # List of waypoint dicts
                        waypoints = [wp["joints"] for wp in waypoint_data if "joints" in wp]
                    elif isinstance(waypoint_data[0], (list, tuple)):
                        # List of joint positions
                        waypoints = waypoint_data
                    else:
                        raise ValueError("Invalid waypoint data format")
                else:
                    raise ValueError("Empty waypoint list")
            else:
                raise ValueError("Invalid waypoint data type")
            
            if not waypoints:
                return "❌ No valid waypoints to execute"
            
            if len(waypoints) == 1:
                # Single waypoint - just move to position
                self.client.write_joints(waypoints[0])
                return f"✅ Moved to waypoint: {waypoints[0]}"
            
            # Multiple waypoints - interpolate between them
            result_messages = []
            for i in range(len(waypoints) - 1):
                start_wp = waypoints[i]
                end_wp = waypoints[i + 1]
                
                self.client.interpolate_waypoint(start_wp, end_wp, steps=steps, timestep=timestep)
                duration = steps * timestep
                result_messages.append(f"✅ Segment {i+1}: {start_wp} → {end_wp} ({duration:.2f}s)")
            
            return "🎉 Waypoint sequence completed!\n" + "\n".join(result_messages)
            
        except Exception as e:
            return f"❌ Error playing waypoint: {e}"
    
    def get_joint_limits(self) -> Dict[str, Dict[str, float]]:
        """
        Get the joint limits for the robot, converted to match read_joints() coordinate system.
        
        Returns:
            Dictionary with joint limits in radians (same units as read_joints())
        """
        try:
            self.ensure_connected()
            
            # Get calibration data from the robot
            calibration = self.client.robot.calibration
            
            # SO100 joint order (matching read_joints() order)
            joint_order = [
                'shoulder_pan', 'shoulder_lift', 'elbow_flex', 
                'wrist_flex', 'wrist_roll', 'gripper'
            ]
            
            # Import the offset from so100_client
            import sys
            sys.path.append(str(Path(__file__).parent.parent.parent.parent))
            from so100_client import OFFSET
            import numpy as np
            
            # Convert motor limits to joint limits using same process as read_joints()
            joint_limits = {}
            for i, joint_name in enumerate(joint_order):
                if joint_name in calibration:
                    motor_cal = calibration[joint_name]
                    
                    # Convert motor limits from degrees to radians (like read_joints does)
                    min_rad = np.radians(motor_cal.range_min)
                    max_rad = np.radians(motor_cal.range_max)
                    
                    # Apply offset (like read_joints does)
                    min_joint = min_rad + OFFSET[i]
                    max_joint = max_rad + OFFSET[i]
                    
                    # Apply sign flip for first joint (like read_joints does)
                    if i == 0:  # shoulder_pan
                        min_joint = -min_joint
                        max_joint = -max_joint
                        # Swap min/max since we flipped the sign
                        min_joint, max_joint = max_joint, min_joint
                    
                    joint_limits[joint_name] = {
                        "min": float(min_joint),
                        "max": float(max_joint)
                    }
                else:
                    # Use default if calibration missing for this joint
                    joint_limits[joint_name] = self.joint_limits.get(f"joint_{i+1}", {"min": -3.14, "max": 3.14})
            
            return {
                "joint_limits": joint_limits,
                "description": "Joint limits in radians (same coordinate system as read_joints())",
                "note": "Converted from motor calibration with offsets and sign corrections applied"
            }
            
        except Exception as e:
            # Fallback to default limits if robot not available
            return {
                "joint_limits": self.joint_limits,
                "description": "Default joint angle limits in radians for SO100 robot",
                "note": f"Using default ranges (robot not available: {e})"
            }
    
    def _load_waypoints_from_file(self, filename: str) -> List[List[float]]:
        """Load waypoints from a JSON file."""
        if not os.path.exists(filename):
            raise FileNotFoundError(f"Waypoint file {filename} does not exist")
        
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
            
            waypoints_data = data.get("waypoints", [])
            if not waypoints_data:
                raise ValueError(f"No waypoints found in {filename}")
            
            # Extract joint positions
            waypoints = []
            for waypoint in waypoints_data:
                joints = waypoint.get("joints", [])
                if joints:
                    waypoints.append(joints)
            
            return waypoints
            
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in waypoint file: {e}")
        except Exception as e:
            raise RuntimeError(f"Error loading waypoints from file: {e}")
    
    def disable_torque(self, joints: Optional[List[str]] = None) -> str:
        """
        Disable torque on specified joints or all joints.
        
        When torque is disabled, the robot becomes compliant and can be moved by hand.
        This is useful for manual positioning, teaching, or safety.
        
        Args:
            joints: List of joint names to disable. If None, disables all joints.
                   Valid names: ['shoulder_pan', 'shoulder_lift', 'elbow_flex', 
                                'wrist_flex', 'wrist_roll', 'gripper']
                   
        Returns:
            Status message indicating success or failure
        """
        try:
            self.ensure_connected()
            
            if joints is None:
                # Disable all joints
                self.client.robot.bus.disable_torque()
                return "✅ Torque disabled on all joints. Robot is now compliant and can be moved by hand."
            else:
                # Disable specific joints
                for joint_name in joints:
                    self.client.robot.bus.disable_torque(joint_name)
                return f"✅ Torque disabled on joints: {', '.join(joints)}"
                
        except Exception as e:
            return f"❌ Error disabling torque: {e}"
    
    def enable_torque(self, joints: Optional[List[str]] = None) -> str:
        """
        Enable torque on specified joints or all joints.
        
        When torque is enabled, the robot actively holds its current position
        and can execute motion commands.
        
        Args:
            joints: List of joint names to enable. If None, enables all joints.
                   Valid names: ['shoulder_pan', 'shoulder_lift', 'elbow_flex', 
                                'wrist_flex', 'wrist_roll', 'gripper']
                   
        Returns:
            Status message indicating success or failure
        """
        try:
            self.ensure_connected()
            
            if joints is None:
                # Enable all joints
                self.client.robot.bus.enable_torque()
                return "✅ Torque enabled on all joints. Robot is now holding position and ready for motion."
            else:
                # Enable specific joints
                for joint_name in joints:
                    self.client.robot.bus.enable_torque(joint_name)
                return f"✅ Torque enabled on joints: {', '.join(joints)}"
                
        except Exception as e:
            return f"❌ Error enabling torque: {e}"