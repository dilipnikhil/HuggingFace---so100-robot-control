"""
Waypoint MCP Server Package
MCP server for SO100 robot waypoint management and playback.
"""

__version__ = "1.0.0"
__author__ = "Developer"
__description__ = "MCP server for SO100 robot waypoint management and playback"

from .waypoint_controller import WaypointController
from .server import main

__all__ = ["WaypointController", "main"] 