# Qwen Vision MCP Server

Local vision model (Qwen3-VL-8B) for image understanding in OpenClaw.

## Features

- 🖼️ Telegram image recognition
- 📸 Detailed image descriptions
- 🚀 Runs on Mac Studio M4 (MPS acceleration)
- 🔒 Fully local, no cloud API calls

## Setup

### 1. Install Dependencies

```bash
cd ~/.openclaw/mcp-servers/qwen-vision
pip install -r requirements.txt
```

### 2. Download Qwen3-VL-8B Model

Place your Qwen3-VL-8B model files in a directory, e.g.:
```
/Users/media/models/Qwen3-VL-8B/
```

### 3. Configure OpenClaw

Add to `~/.openclaw/openclaw.json` under `mcpServers`:

```json
{
  "mcpServers": {
    "qwen-vision": {
      "command": "python3",
      "args": ["-u", "/Users/media/.openclaw/mcp-servers/qwen-vision/server.py"],
      "env": {
        "MODEL_PATH": "/Users/media/models/Qwen3-VL-8B"
      }
    }
  }
}
```

**Important**: Update `MODEL_PATH` to your actual model location.

### 4. Test the MCP Server

```bash
# Test with mcporter
mcporter list

# Should show: qwen-vision

# Test image description
mcporter call 'qwen-vision.describe_image("/path/to/test-image.jpg")'
```

### 5. Configure Tool Priority

Update `~/.openclaw/workspace/MEMORY.md`:

```markdown
| 图片理解 | qwen-vision MCP (本地) | qwen3.5-plus (云端) |
```

This tells OpenClaw to prefer local model over cloud API.

### 6. Restart Gateway

```bash
openclaw gateway restart
```

## Usage

### From Telegram

Just send a photo to your OpenClaw bot and ask:
- "What's in this image?"
- "Read the text in this picture"
- "Describe this photo"

OpenClaw will automatically route to `qwen-vision.describe_image`.

### Custom Prompts

The MCP tool supports custom prompts:

```python
describe_image(
    image_source="/path/to/image.jpg",
    prompt="Extract all text visible in this image",
    max_length=1024
)
```

## Architecture

```
Telegram Photo → OpenClaw Gateway
                     ↓
         Check available MCP tools
                     ↓
     qwen-vision.describe_image() ✅ (local, fast)
                     ↓
         Qwen3-VL-8B on M4 MPS
                     ↓
         Text description returned
```

If qwen-vision unavailable, falls back to qwen3.5-plus (cloud API).

## Performance

- **First request**: ~5-10s (model loading)
- **Subsequent requests**: ~2-3s per image
- **Memory usage**: ~16GB (model in memory)

The model stays loaded in memory after first use for fast subsequent requests.

## Troubleshooting

### Model fails to load

Check `MODEL_PATH` env var points to correct location:
```bash
ls $MODEL_PATH/config.json  # Should exist
```

### MPS not available

Falls back to CPU automatically. Check logs:
```
[QwenVision] Using device: cpu
```

### Out of memory

Reduce max_length or unload model between requests (set `LAZY_UNLOAD=true`).

## Files

- `server.py` - MCP server entry point
- `qwen_model.py` - Model wrapper with MPS support
- `requirements.txt` - Python dependencies
- `README.md` - This file
