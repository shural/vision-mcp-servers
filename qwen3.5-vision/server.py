#!/usr/bin/env python3
"""
Qwen3.5 Vision MCP Server
Provides image understanding capabilities using Qwen3.5-VL-9B
"""

import asyncio
import base64
import os
import sys
from pathlib import Path
from typing import Any

from mcp.server import Server
from mcp.types import Tool, TextContent
from mcp.server.stdio import stdio_server

# Feature flag: USE_VLLM_MLX=true for optimized MLX backend
USE_MLX = os.getenv('USE_VLLM_MLX', 'false').lower() == 'true'

if USE_MLX:
    from qwen_model_mlx import QwenVisionModelMLX
    model = QwenVisionModelMLX()
    print("[Server] Using mlx-vlm backend (OPTIMIZED - 2x faster, native Apple Silicon)")
else:
    from qwen_model import QwenVisionModel
    model = QwenVisionModel()
    print("[Server] Using transformers backend (LEGACY)")


# Define tools
TOOLS = [
    Tool(
        name="describe_image",
        description=(
            "Generate detailed text description of an image using Qwen3.5-VL-9B. "
            "Supports local file paths, base64-encoded images. "
            "Use for: Telegram photos, screenshots, diagrams, charts, code screenshots."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "image_source": {
                    "type": "string",
                    "description": (
                        "Image source: file path (e.g., /tmp/photo.jpg) or "
                        "base64-encoded data (e.g., data:image/jpeg;base64,...)"
                    )
                },
                "image": {
                    "type": "string",
                    "description": (
                        "Alias for image_source. Image source: file path or "
                        "base64-encoded data (e.g., data:image/jpeg;base64,...)"
                    )
                },
                "prompt": {
                    "type": "string",
                    "description": "Custom prompt for image description",
                    "default": "Describe this image in detail."
                },
                "max_length": {
                    "type": "integer",
                    "description": "Maximum tokens for generated description (default: 1024, supports higher values for detailed analysis with chain-of-thought reasoning)",
                    "default": 1024,
                    "minimum": 1
                }
            },
            # Accept either image_source or image parameter
            "required": []
        }
    )
]


def save_base64_image(base64_str: str) -> str:
    """
    Save base64-encoded image to temp file

    Args:
        base64_str: Base64 string (with or without data URI prefix)

    Returns:
        Path to saved temp file
    """
    import tempfile
    import uuid

    # Remove data URI prefix if present
    if base64_str.startswith("data:"):
        base64_str = base64_str.split(",", 1)[1]

    # Decode
    image_data = base64.b64decode(base64_str)

    # Save to temp file
    temp_path = Path(tempfile.gettempdir()) / f"qwen35_vision_{uuid.uuid4()}.jpg"
    temp_path.write_bytes(image_data)

    return str(temp_path)


async def handle_describe_image(arguments: dict[str, Any]) -> list[TextContent]:
    """Handle describe_image tool call"""

    # Accept both "image_source" and "image" parameter names for compatibility
    image_source = arguments.get("image_source") or arguments.get("image")
    prompt = arguments.get("prompt", "Describe this image in detail.")
    max_length = arguments.get("max_length", 1024)

    if not image_source:
        return [TextContent(
            type="text",
            text="Error: image_source or image parameter is required"
        )]

    # Strip file:// URI prefix if present (OpenClaw sends file:// URIs)
    if image_source.startswith("file://"):
        from urllib.parse import unquote, urlparse
        parsed = urlparse(image_source)
        image_source = unquote(parsed.path)

    # Handle base64 images
    if image_source.startswith("data:") or (
        len(image_source) > 100 and "/" not in image_source
    ):
        try:
            image_path = save_base64_image(image_source)
            cleanup = True
        except Exception as e:
            return [TextContent(
                type="text",
                text=f"Error decoding base64 image: {e}"
            )]
    else:
        # Assume it's a file path
        image_path = image_source
        cleanup = False

        # Verify file exists
        if not Path(image_path).exists():
            return [TextContent(
                type="text",
                text=f"Error: Image file not found: {image_path}"
            )]

    # Process image
    try:
        description = model.describe_image(
            image_path=image_path,
            prompt=prompt,
            max_length=max_length
        )

        result_text = f"**Image Description:**\n\n{description}"

        return [TextContent(type="text", text=result_text)]

    except Exception as e:
        return [TextContent(
            type="text",
            text=f"Error processing image: {e}"
        )]

    finally:
        # Cleanup temp file if we created one
        if cleanup and Path(image_path).exists():
            Path(image_path).unlink()


async def main():
    """Run the MCP server"""

    server = Server("qwen3.5-vision")

    @server.list_tools()
    async def list_tools() -> list[Tool]:
        return TOOLS

    @server.call_tool()
    async def call_tool(name: str, arguments: Any) -> list[TextContent]:
        if name == "describe_image":
            return await handle_describe_image(arguments)
        else:
            return [TextContent(
                type="text",
                text=f"Unknown tool: {name}"
            )]

    # Run server
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
