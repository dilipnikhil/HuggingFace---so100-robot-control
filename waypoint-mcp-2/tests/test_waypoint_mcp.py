"""
Basic tests for Waypoint MCP Server
"""

import pytest
import json
from unittest.mock import Mock, patch
import sys
from pathlib import Path

# Add src to path for testing
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from waypoint_mcp.waypoint_controller import WaypointController


class TestWaypointController:
    """Test cases for WaypointController"""
    
    def test_init(self):
        """Test controller initialization"""
        controller = WaypointController("/dev/ttyACM1")
        assert controller.port == "/dev/ttyACM1"
        assert not controller._connected
        assert controller.client is None
    
    def test_joint_limits(self):
        """Test joint limits retrieval"""
        controller = WaypointController()
        limits = controller.get_joint_limits()
        
        assert "joint_limits" in limits
        assert "description" in limits
        assert len(limits["joint_limits"]) == 6  # 6 joints
        
        # Check shoulder_pan limits exist (using new joint naming)
        assert "shoulder_pan" in limits["joint_limits"]
        assert "min" in limits["joint_limits"]["shoulder_pan"]
        assert "max" in limits["joint_limits"]["shoulder_pan"]
        
        # Verify values are in radians (should be reasonable values, not huge degrees)
        shoulder_pan_range = limits["joint_limits"]["shoulder_pan"]["max"] - limits["joint_limits"]["shoulder_pan"]["min"]
        assert shoulder_pan_range <= 7  # Should be <= ~2*pi for most joints
    
    @patch('waypoint_mcp.waypoint_controller.SO100Client')
    def test_read_waypoint_mock(self, mock_so100_client):
        """Test waypoint reading with mocked SO100Client"""
        # Mock the SO100Client
        mock_client_instance = Mock()
        mock_client_instance.read_joints.return_value = [0, 90, -45, 0, 0, 0]
        mock_so100_client.return_value = mock_client_instance
        
        controller = WaypointController()
        waypoint = controller.read_waypoint("test_waypoint")
        
        assert waypoint["name"] == "test_waypoint"
        assert waypoint["joints"] == [0, 90, -45, 0, 0, 0]
        assert waypoint["type"] == "joint_positions"
        assert "timestamp" in waypoint
    
    def test_load_waypoints_from_file_not_found(self):
        """Test loading waypoints from non-existent file"""
        controller = WaypointController()
        
        with pytest.raises(FileNotFoundError):
            controller._load_waypoints_from_file("nonexistent.json")
    
    def test_load_waypoints_from_file_invalid_json(self, tmp_path):
        """Test loading waypoints from invalid JSON file"""
        # Create a temporary file with invalid JSON
        test_file = tmp_path / "invalid.json"
        test_file.write_text("invalid json content")
        
        controller = WaypointController()
        
        with pytest.raises(ValueError, match="Invalid JSON"):
            controller._load_waypoints_from_file(str(test_file))
    
    def test_load_waypoints_from_file_valid(self, tmp_path):
        """Test loading waypoints from valid JSON file"""
        # Create a temporary file with valid waypoint data
        waypoint_data = {
            "metadata": {"created": "2024-01-01T00:00:00"},
            "waypoints": [
                {"name": "wp1", "joints": [0, 0, 0, 0, 0, 0]},
                {"name": "wp2", "joints": [90, 0, 0, 0, 0, 0]}
            ]
        }
        
        test_file = tmp_path / "valid.json"
        test_file.write_text(json.dumps(waypoint_data))
        
        controller = WaypointController()
        waypoints = controller._load_waypoints_from_file(str(test_file))
        
        assert len(waypoints) == 2
        assert waypoints[0] == [0, 0, 0, 0, 0, 0]
        assert waypoints[1] == [90, 0, 0, 0, 0, 0]


if __name__ == "__main__":
    pytest.main([__file__]) 