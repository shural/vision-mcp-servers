#!/usr/bin/env python3
"""
JoyCaption MCP Server
Provides high-quality image captioning using LLaVA + Llama 3.1 8B (MLX)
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

from joycaption_model import JoyCaptionModel

# Initialize model
model = JoyCaptionModel()

# Define tools
TOOLS = [
    Tool(
        name="caption_image",
        description=(
            "Generate detailed, high-quality captions for images using JoyCaption "
            "(LLaVA + Llama 3.1 8B). Optimized for descriptive captions to train "
            "diffusion models. Supports various caption styles via prompts."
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
                    "description": "Alias for image_source"
                },
                "prompt": {
                    "type": "string",
                    "description": (
                        "Caption instruction prompt. Examples: "
                        "'Write a descriptive caption for this image.', "
                        "'Write a long descriptive caption in a formal tone.', "
                        "'Describe this image in detail for training a diffusion model.'"
                    ),
                    "default": "Write a descriptive caption for this image."
                },
                "max_tokens": {
                    "type": "integer",
                    "description": "Maximum tokens to generate (default: 512)",
                    "default": 512,
                    "minimum": 1,
                    "maximum": 2048
                },
                "temperature": {
                    "type": "number",
                    "description": "Sampling temperature (0.0-1.0, default: 0.6)",
                    "default": 0.6,
                    "minimum": 0.0,
                    "maximum": 2.0
                },
                "top_p": {
                    "type": "number",
                    "description": "Nucleus sampling threshold (default: 0.9)",
                    "default": 0.9,
                    "minimum": 0.0,
                    "maximum": 1.0
                }
            },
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
    temp_path = Path(tempfile.gettempdir()) / f"joycaption_{uuid.uuid4()}.jpg"
    temp_path.write_bytes(image_data)

    return str(temp_path)


async def handle_caption_image(arguments: dict[str, Any]) -> list[TextContent]:
    """Handle caption_image tool call"""

    # Accept both "image_source" and "image" parameter names
    image_source = arguments.get("image_source") or arguments.get("image")
    prompt = arguments.get("prompt", "Write a descriptive caption for this image.")
    max_tokens = arguments.get("max_tokens", 512)
    temperature = arguments.get("temperature", 0.6)
    top_p = arguments.get("top_p", 0.9)

    if not image_source:
        return [TextContent(
            type="text",
            text="Error: image_source or image parameter is required"
        )]

    # Strip file:// URI prefix if present
    if image_source.startswith("file://"):
        from urllib.parse import unquote, urlparse
        parsed = urlparse(image_source)
        image_source = unquote(parsed.path)

    # Handle base64 images
    cleanup = False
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

    # Generate caption
    try:
        caption = model.caption_image(
            image_path=image_path,
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
        )

        result_text = f"**Image Caption:**\n\n{caption}"

        return [TextContent(type="text", text=result_text)]

    except Exception as e:
        return [TextContent(
            type="text",
            text=f"Error generating caption: {e}"
        )]

    finally:
        # Cleanup temp file if we created one
        if cleanup and Path(image_path).exists():
            Path(image_path).unlink()


async def main():
    """Run the MCP server"""

    server = Server("joycaption")

    @server.list_tools()
    async def list_tools() -> list[Tool]:
        return TOOLS

    @server.call_tool()
    async def call_tool(name: str, arguments: Any) -> list[TextContent]:
        if name == "caption_image":
            return await handle_caption_image(arguments)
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
