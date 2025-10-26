#!/usr/bin/env python3
"""
Waypoint MCP Server
Entry point for the MCP server providing SO100 robot waypoint functionality.
"""

import argparse
import sys
from src.waypoint_mcp.server import main as server_main

def main():
    """Main entry point with argument parsing."""
    parser = argparse.ArgumentParser(
        description='Waypoint MCP Server for SO100 Robot',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Start server with HTTP transport (recommended)
  python main.py --transport streamable-http --port 8080
  
  # Start server with stdio transport (for MCP clients)
  python main.py --transport stdio
  
  # Start server with custom host and port
  python main.py --host 192.168.1.100 --port 9000
  
  # Start server with auto-assigned port
  python main.py
        """
    )
    
    parser.add_argument('--transport', 
                       choices=['stdio', 'sse', 'streamable-http'], 
                       default='streamable-http',
                       help='Transport protocol (default: streamable-http for internet deployment)')
    
    parser.add_argument('--host', default='0.0.0.0',
                       help='Host address (default: 0.0.0.0 for external access)')
    
    parser.add_argument('--port', type=int, default=None,
                       help='Port number (auto-assigned if not specified)')
    
    parser.add_argument('--robot-port', default='/dev/ttyACM1',
                       help='Serial port for SO100 robot connection (default: /dev/ttyACM1)')
    
    args = parser.parse_args()
    
    print("🤖 Waypoint MCP Server for SO100 Robot")
    print("=" * 50)
    print(f"🔗 Transport: {args.transport}")
    if args.transport != 'stdio':
        print(f"🌐 Host: {args.host}")
        if args.port:
            print(f"🔌 Port: {args.port}")
        else:
            print("🔌 Port: Auto-assigned")
    print(f"📡 Robot Port: {args.robot_port}")
    print("=" * 50)
    
    try:
        server_main(
            transport=args.transport,
            host=args.host,
            port=args.port
        )
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"❌ Server error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
