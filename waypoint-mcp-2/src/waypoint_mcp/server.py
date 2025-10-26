"""
Waypoint MCP Server - MCP Server Implementation
Contains MCP server logic and tool definitions for SO100 robot waypoint management.
"""

import json
import sys
import random
from pathlib import Path
from typing import Any, Dict, Optional, Union, List
from mcp.server.fastmcp import FastMCP

# Import domain logic (graceful import handling)
try:
    from .waypoint_controller import WaypointController
    waypoint_controller = None  # Will be initialized when first needed
except ImportError as e:
    print(f"Warning: Failed to import waypoint controller: {e}")
    waypoint_controller = None

# Create FastMCP server instance
mcp = FastMCP("Waypoint MCP Server")

# Port management
def get_available_port() -> int:
    """Get an available port, avoiding conflicts with .mcp-port file."""
    mcp_port_file = Path("../../.mcp-port")
    used_ports = set()
    
    if mcp_port_file.exists():
        with open(mcp_port_file, 'r') as f:
            for line in f:
                if ':' in line:
                    _, port = line.strip().split(':')
                    used_ports.add(int(port))
    
    # Find available port in range 8000-9000
    for _ in range(100):  # Try up to 100 times
        port = random.randint(8000, 9000)
        if port not in used_ports:
            return port
    
    raise RuntimeError("No available ports in range 8000-9000")

def register_port(service_name: str, port: int):
    """Register a service port in the .mcp-port file."""
    mcp_port_file = Path("../../.mcp-port")
    
    # Read existing ports
    existing_ports = []
    if mcp_port_file.exists():
        with open(mcp_port_file, 'r') as f:
            existing_ports = f.readlines()
    
    # Add new port entry
    new_entry = f"{service_name}:{port}\n"
    with open(mcp_port_file, 'w') as f:
        f.writelines(existing_ports)
        f.write(new_entry)

def get_controller(port: str = "/dev/ttyACM1") -> WaypointController:
    """Get or create waypoint controller instance."""
    global waypoint_controller
    if waypoint_controller is None:
        if WaypointController is None:
            raise RuntimeError("WaypointController not available")
        waypoint_controller = WaypointController(port=port)
    return waypoint_controller

@mcp.tool()
def read_waypoint(name: Optional[str] = None, port: str = "/dev/ttyACM1") -> str:
    """
    Read the current joint positions from the SO100 robot as a waypoint.
    
    The SO100 is a 6-DOF robotic arm with the following joint configuration:
    
    Joint Layout (from base to end-effector):
    - Joint 0 (shoulder_pan): Base rotation, rotates the entire arm left/right
    - Joint 1 (shoulder_lift): Shoulder pitch, lifts/lowers the upper arm  
    - Joint 2 (elbow_flex): Elbow bend, extends/flexes the forearm
    - Joint 3 (wrist_flex): Wrist pitch, tilts the end-effector up/down
    - Joint 4 (wrist_roll): Wrist roll, rotates the end-effector around its axis
    - Joint 5 (gripper): Gripper opening, controls finger separation
    
    Units and Coordinate System:
    - All joint angles are returned in RADIANS
    - Coordinate system matches the robot's kinematic model with calibration offsets applied
    - Positive angles follow right-hand rule conventions for each joint
    - Values are directly compatible with play_waypoint() tool for motion execution
    
    Typical Joint Ranges (approximate):
    - shoulder_pan: ±180° (±3.14 rad) - full rotation
    - shoulder_lift: ±90° (±1.57 rad) - limited vertical range  
    - elbow_flex: ±180° (±3.14 rad) - full elbow extension
    - wrist_flex: ±180° (±3.14 rad) - wrist pitch range
    - wrist_roll: ±180° (±3.14 rad) - continuous wrist rotation
    - gripper: varies based on gripper type and calibration
    
    Use Cases:
    - Capture current robot pose for later playback
    - Record teaching points for trajectory planning
    - Create reference positions for pick-and-place operations
    - Establish home/safe positions for robot initialization
    
    Args:
        name: Optional name for the waypoint (auto-generated timestamp if not provided)
        port: Serial port for robot connection (default: /dev/ttyACM1)
        
    Returns:
        JSON string containing:
        - timestamp: ISO format timestamp when waypoint was captured
        - joints: Array of 6 joint angles in radians [shoulder_pan, shoulder_lift, elbow_flex, wrist_flex, wrist_roll, gripper]
        - type: "joint_positions" identifier
        - name: Waypoint identifier for reference
        
    Example Return:
    {
      "timestamp": "2024-01-15T10:30:45.123456",
      "joints": [0.0, -0.785, 1.57, -0.785, 0.0, 0.0],
      "type": "joint_positions", 
      "name": "home_position"
    }
    
    Safety Note: Always verify joint limits using get_joint_limits() before commanding motion.
    """
    try:
        controller = get_controller(port)
        waypoint = controller.read_waypoint(name)
        return json.dumps(waypoint, indent=2)
    except Exception as e:
        return f"❌ Error reading waypoint: {str(e)}"

@mcp.tool()
def play_waypoint(
    waypoint_data: Union[str, Dict[str, Any], List[Any]], 
    steps: int = 50,
    timestep: float = 0.02,
    port: str = "/dev/ttyACM1"
) -> str:
    """
    Execute waypoint(s) on the SO100 robot with smooth interpolation between positions.
    
    This tool commands the 6-DOF SO100 robotic arm to move through specified joint positions.
    For multiple waypoints, the robot smoothly interpolates between positions using linear
    interpolation in joint space.
    
    Joint Interpretation (6 joints in radians):
    - joints[0] (shoulder_pan): Base rotation - positive rotates counterclockwise from above
    - joints[1] (shoulder_lift): Shoulder pitch - positive lifts upper arm upward  
    - joints[2] (elbow_flex): Elbow flexion - positive bends elbow inward
    - joints[3] (wrist_flex): Wrist pitch - positive tilts end-effector down
    - joints[4] (wrist_roll): Wrist rotation - positive follows right-hand rule
    - joints[5] (gripper): Gripper control - value depends on gripper type
    
    Motion Behavior:
    - Single waypoint: Robot moves directly to the specified position
    - Multiple waypoints: Robot interpolates smoothly between consecutive positions
    - Interpolation control: Configurable steps and timing for speed/smoothness trade-offs
    - Motion is executed in joint space (not Cartesian space)
    
    Safety Features:
    - Respects joint limits from robot calibration
    - Smooth acceleration/deceleration between waypoints
    - Motion can be interrupted with emergency stop
    
    Motion Control Parameters:
    - steps: Number of interpolation steps between waypoints (default: 50)
      * Higher values (100-200): Smoother motion, longer execution time
      * Lower values (10-30): Faster motion, less smooth
      * Each step represents one position command to the robot
      
    - timestep: Time between interpolation steps in seconds (default: 0.02 = 20ms)
      * Smaller values (0.01): Faster motion, higher control frequency
      * Larger values (0.05): Slower motion, lower control frequency  
      * Total segment time = steps × timestep (default: 1.0 second per segment)
    
    Args:
        waypoint_data: Can be one of:
            - String: Path to JSON file containing waypoints (from record scripts)
            - Dict: Single waypoint with 'joints' key containing 6 joint angles in radians
            - List: Either list of waypoint dicts or list of 6-element joint angle arrays
        steps: Number of interpolation steps between waypoints (default: 50)
        timestep: Time between steps in seconds (default: 0.02)
        port: Serial port for robot connection (default: /dev/ttyACM1)
        
    Returns:
        Status message indicating success or failure with execution details
        
    Examples:
        # Play waypoints from recorded file
        play_waypoint("my_recorded_sequence.json")
        
        # Move to single position (home pose)
        play_waypoint({"joints": [0.0, -0.785, 1.57, -0.785, 0.0, 0.0]})
        
        # Execute pick-and-place sequence (default speed)
        play_waypoint([
            [0.0, -0.5, 1.2, -0.7, 0.0, 0.0],    # Approach position
            [0.0, -0.2, 0.8, -0.6, 0.0, 0.0],    # Pick position  
            [0.0, -0.5, 1.2, -0.7, 0.0, 0.02],   # Lift with gripper closed
            [1.57, -0.5, 1.2, -0.7, 0.0, 0.02]   # Place position
        ])
        
        # Smooth slow motion (more steps, same timestep)
        play_waypoint(waypoint_sequence, steps=100, timestep=0.02)
        
        # Fast motion (fewer steps, smaller timestep)  
        play_waypoint(waypoint_sequence, steps=25, timestep=0.01)
        
        # Very smooth motion (more steps, larger timestep for careful positioning)
        play_waypoint(precision_waypoints, steps=150, timestep=0.03)
        
        # Compatible with read_waypoint() output
        current_pose = read_waypoint("current")
        # ... modify joints as needed ...  
        play_waypoint(current_pose)
    
    Safety Warning: Ensure workspace is clear before execution. Robot will move immediately
    when this tool is called. Use get_joint_limits() to verify position safety.
    """
    try:
        controller = get_controller(port)
        result = controller.play_waypoint(waypoint_data, steps=steps, timestep=timestep)
        return result
    except Exception as e:
        return f"❌ Error playing waypoint: {str(e)}"

@mcp.tool()
def get_joint_limits(port: str = "/dev/ttyACM1") -> str:
    """
    Get the joint angle limits for the SO100 robot in the same coordinate system as read_waypoint().
    
    This tool provides the safe operating range for each joint of the SO100 robotic arm.
    The limits are extracted from the robot's calibration data and converted to match
    the coordinate system used by read_waypoint() and play_waypoint() tools.
    
    Joint Limit Information:
    - shoulder_pan (Joint 0): Base rotation limits - typically ±180° for full rotation
    - shoulder_lift (Joint 1): Shoulder pitch limits - typically ±90° for safe operation  
    - elbow_flex (Joint 2): Elbow flexion limits - typically ±180° for full extension
    - wrist_flex (Joint 3): Wrist pitch limits - typically ±180° for full range
    - wrist_roll (Joint 4): Wrist rotation limits - typically ±180° for continuous rotation
    - gripper (Joint 5): Gripper limits - varies based on gripper type and calibration
    
    Coordinate System:
    - All limits are in RADIANS (same units as read_waypoint/play_waypoint)
    - Includes calibration offsets applied by the robot firmware
    - Accounts for mechanical constraints and safety margins
    - Compatible with joint positions from read_waypoint() tool
    
    Data Sources:
    - When robot connected: Actual calibrated limits from robot's EEPROM/calibration file
    - When robot disconnected: Conservative default limits for safety
    
    Use Cases:
    - Validate waypoint positions before executing motion
    - Plan trajectories within safe joint ranges  
    - Implement software safety checks in applications
    - Generate random valid joint configurations for testing
    
    Args:
        port: Serial port for robot connection (default: /dev/ttyACM1)
        
    Returns:
        JSON string containing:
        - joint_limits: Dictionary with min/max values for each joint in radians
        - description: Information about the coordinate system and units
        - note: Source of the limit data (calibrated vs default)
        
    Example Return:
    {
      "joint_limits": {
        "shoulder_pan": {"min": -3.142, "max": 3.142},
        "shoulder_lift": {"min": -1.571, "max": 1.571},
        "elbow_flex": {"min": -3.142, "max": 3.142},
        "wrist_flex": {"min": -3.142, "max": 3.142},
        "wrist_roll": {"min": -3.142, "max": 3.142},
        "gripper": {"min": -3.142, "max": 3.142}
      },
      "description": "Joint limits in radians (same coordinate system as read_joints())",
      "note": "Converted from motor calibration with offsets and sign corrections applied"
    }
    
    Safety Note: Always check joint limits before commanding robot motion to prevent
    mechanical damage and ensure safe operation.
    """
    try:
        controller = get_controller(port)
        limits = controller.get_joint_limits()
        return json.dumps(limits, indent=2)
    except Exception as e:
        return f"❌ Error getting joint limits: {str(e)}"

@mcp.tool()
def disable_torque(joints: Optional[List[str]] = None, port: str = "/dev/ttyACM1") -> str:
    """
    Disable torque on the SO100 robot joints, making the robot compliant for manual positioning.
    
    When torque is disabled, the robot motors are turned off and the robot becomes "limp".
    This allows you to manually move the robot by hand, which is useful for:
    
    Safety Features:
    - Makes robot safe to touch and interact with
    - Prevents robot from applying force if something goes wrong
    - Allows emergency manual positioning
    
    Teaching and Setup:
    - Position robot manually for waypoint recording
    - Move robot to safe positions before maintenance
    - Demonstrate desired poses by hand guidance
    - Set up initial robot configuration
    
    Joint Control Options:
    - All joints: Disable torque on entire robot (default)
    - Specific joints: Disable only selected joints for partial compliance
    - Mixed mode: Keep some joints holding while others are free
    
    Available Joint Names:
    - shoulder_pan: Base rotation joint
    - shoulder_lift: Shoulder pitch joint  
    - elbow_flex: Elbow flexion joint
    - wrist_flex: Wrist pitch joint
    - wrist_roll: Wrist rotation joint
    - gripper: Gripper control joint
    
    Behavior After Disabling:
    - Robot will not hold position (gravity will affect pose)
    - Manual positioning becomes possible and safe
    - Robot cannot execute motion commands until torque is re-enabled
    - Current position can still be read with read_waypoint()
    
    Args:
        joints: Optional list of specific joint names to disable. 
               If None (default), disables torque on all joints.
               Example: ["shoulder_pan", "shoulder_lift"] to disable only shoulder joints
        port: Serial port for robot connection (default: /dev/ttyACM1)
        
    Returns:
        Status message indicating which joints had torque disabled
        
    Examples:
        # Disable all joints (robot goes completely limp)
        disable_torque()
        
        # Disable only shoulder joints for upper arm positioning
        disable_torque(["shoulder_pan", "shoulder_lift"])
        
        # Disable wrist for end-effector adjustment
        disable_torque(["wrist_flex", "wrist_roll"])
    
    Safety Warning: Robot will not hold position when torque is disabled. 
    Ensure robot is supported or in a safe pose to prevent falling due to gravity.
    """
    try:
        controller = get_controller(port)
        result = controller.disable_torque(joints)
        return result
    except Exception as e:
        return f"❌ Error disabling torque: {str(e)}"

@mcp.tool()
def enable_torque(joints: Optional[List[str]] = None, port: str = "/dev/ttyACM1") -> str:
    """
    Enable torque on the SO100 robot joints, allowing the robot to hold position and execute motion.
    
    When torque is enabled, the robot motors actively control their positions and can:
    - Hold the current pose against gravity and external forces
    - Execute motion commands from play_waypoint()
    - Maintain precise positioning for manipulation tasks
    
    Motion Capabilities:
    - Position holding: Robot maintains current joint angles
    - Motion execution: Can move to new waypoints and trajectories  
    - Force application: Motors can apply torque for manipulation
    - Precise control: Accurate positioning for pick-and-place operations
    
    Joint Control Options:
    - All joints: Enable torque on entire robot (default, recommended for motion)
    - Specific joints: Enable only selected joints for partial control
    - Sequential enabling: Enable joints one by one for controlled startup
    
    Available Joint Names:
    - shoulder_pan: Base rotation joint
    - shoulder_lift: Shoulder pitch joint  
    - elbow_flex: Elbow flexion joint
    - wrist_flex: Wrist pitch joint
    - wrist_roll: Wrist rotation joint
    - gripper: Gripper control joint
    
    Typical Usage Workflow:
    1. disable_torque() - Make robot safe for positioning
    2. Position robot manually or read current pose
    3. enable_torque() - Prepare robot for motion
    4. play_waypoint() - Execute desired motion sequence
    
    Behavior After Enabling:
    - Robot immediately holds current position
    - Ready to execute waypoint commands
    - Will resist manual movement (use disable_torque() first)
    - Can apply forces for manipulation tasks
    
    Args:
        joints: Optional list of specific joint names to enable.
               If None (default), enables torque on all joints.
               Example: ["shoulder_pan", "shoulder_lift"] to enable only shoulder joints
        port: Serial port for robot connection (default: /dev/ttyACM1)
        
    Returns:
        Status message indicating which joints had torque enabled
        
    Examples:
        # Enable all joints (standard for motion execution)
        enable_torque()
        
        # Enable only arm joints, keep gripper compliant
        enable_torque(["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll"])
        
        # Enable just gripper for grasping while arm stays put
        enable_torque(["gripper"])
    
    Safety Warning: Robot will hold position and resist movement when torque is enabled.
    Ensure robot is in a safe pose before enabling torque to prevent sudden movements.
    """
    try:
        controller = get_controller(port)
        result = controller.enable_torque(joints)
        return result
    except Exception as e:
        return f"❌ Error enabling torque: {str(e)}"

def main(transport: str = "streamable-http", host: str = "0.0.0.0", port: Optional[int] = None):
    """
    Main function to run the MCP server.
    
    Args:
        transport: Transport protocol ('stdio', 'sse', 'streamable-http')
        host: Host address (default: 0.0.0.0)
        port: Port number (auto-assigned if None)
    """
    if transport == "stdio":
        # For stdio transport, run directly
        mcp.run(transport="stdio")
    else:
        # For HTTP transports, handle port management
        if port is None:
            port = get_available_port()
        
        try:
            # Register the port
            register_port("waypoint-mcp", port)
            print(f"🚀 Starting Waypoint MCP Server on {host}:{port}")
            print(f"🔗 Available at: http://{host}:{port}")
            print(f"📊 Transport: {transport}")
            print("\n🔧 Available Tools:")
            print("  • read_waypoint - Read current robot position")
            print("  • play_waypoint - Execute waypoint sequences")
            print("  • get_joint_limits - Get joint angle limits")
            print("  • disable_torque - Make robot compliant for manual positioning")
            print("  • enable_torque - Enable motors for position holding and motion")
            print("\n⚠️  Make sure the SO100 robot is connected and accessible!")
            
            # Run the server
            if transport == "streamable-http":
                import uvicorn
                uvicorn.run(mcp.streamable_http_app, host=host, port=port)
            elif transport == "sse":
                import uvicorn
                uvicorn.run(mcp.sse_app, host=host, port=port)
            else:
                mcp.run(transport)
            
        except KeyboardInterrupt:
            print("\n🛑 Server stopped by user")
        except Exception as e:
            print(f"❌ Server error: {e}")
            sys.exit(1)

if __name__ == "__main__":
    main() 