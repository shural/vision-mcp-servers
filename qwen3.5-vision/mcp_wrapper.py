#!/usr/bin/env python3
"""Wrapper to run qwen3.5-vision MCP server from correct directory."""
import sys
import os

# Set project directory
project_dir = '/Users/media/.openclaw/mcp-servers/qwen3.5-vision'

# Change to project dir so relative imports work
os.chdir(project_dir)

# Add project dir to path for imports
sys.path.insert(0, project_dir)

# Import and run
if __name__ == "__main__":
    import server
    import asyncio
    asyncio.run(server.main())
