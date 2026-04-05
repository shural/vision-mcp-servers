# Qwen Vision MCP Server - Setup Guide

## ✅ Built Successfully

The MCP server is ready at: `~/.openclaw/mcp-servers/qwen-vision/`

## 📋 Setup Steps (When Model Downloaded)

### Step 1: Update Model Path Placeholder

After you download Qwen3-VL-8B, note its location. For example:
```
/Users/media/models/Qwen3-VL-8B/
```

### Step 2: Add to ~/.claude.json

Add this configuration to `~/.claude.json` under the `"mcpServers"` section (around line 134):

```json
"qwen-vision": {
  "command": "python3",
  "args": ["-u", "/Users/media/.openclaw/mcp-servers/qwen-vision/server.py"],
  "env": {
    "MODEL_PATH": "/Users/media/models/Qwen3-VL-8B",
    "PYTHONUNBUFFERED": "1"
  },
  "type": "stdio"
},
```

**⚠️ Important**: Replace `/Users/media/models/Qwen3-VL-8B` with your actual model path!

### Step 3: Install Dependencies

```bash
cd ~/.openclaw/mcp-servers/qwen-vision
pip install -r requirements.txt
```

This installs:
- `mcp` - MCP SDK
- `torch` - PyTorch with MPS support
- `transformers` - Hugging Face Transformers
- `Pillow` - Image processing

### Step 4: Test MCP Server

```bash
# List available MCP servers
mcporter list

# Should show: qwen-vision

# Test with a sample image
mcporter call 'qwen-vision.describe_image("/path/to/test-image.jpg")'
```

### Step 5: Update MEMORY.md Tool Priority

Edit `~/.openclaw/workspace/MEMORY.md` to prefer local model:

```markdown
| 图片理解 | qwen-vision MCP (本地) | qwen3.5-plus (云端) |
```

This tells OpenClaw to try local model first, fallback to cloud API if unavailable.

### Step 6: Restart OpenClaw Gateway

```bash
openclaw gateway restart
```

## 🧪 Testing

### From Telegram

1. Send a photo to your OpenClaw bot
2. Ask: "What's in this image?" or "Describe this photo"
3. OpenClaw should use `qwen-vision.describe_image()` automatically

### Manual Testing

```bash
# Test with mcporter
mcporter call 'qwen-vision.describe_image("/tmp/test.jpg", "Extract all text from this image")'
```

## 📊 Expected Performance (M4 Mac Studio)

- **First request**: 5-10s (model loading)
- **Subsequent requests**: 2-3s per image
- **Memory usage**: ~16GB VRAM
- **Device**: MPS (Metal Performance Shaders)

## 🔧 Troubleshooting

### Model not found
```
Error: Failed to load model: [Errno 2] No such file or directory
```
→ Check MODEL_PATH in ~/.claude.json points to correct location

### MCP server not listed
```bash
mcporter list  # qwen-vision not shown
```
→ Check ~/.claude.json syntax (trailing commas, quotes)
→ Restart Claude Code

### Out of memory
→ Close other applications
→ Reduce max_length parameter: `describe_image(..., max_length=256)`

## 📁 File Structure

```
~/.openclaw/mcp-servers/qwen-vision/
├── server.py              # MCP server entry point
├── qwen_model.py         # Model wrapper (MPS optimized)
├── requirements.txt      # Python dependencies
├── README.md            # Full documentation
├── SETUP.md             # This file
└── __init__.py          # Package marker
```

## 🎯 What This Enables

✅ Local image understanding (no cloud API)
✅ Telegram photo descriptions
✅ Screenshot text extraction
✅ Diagram/chart analysis
✅ Privacy (all processing local)

## 📌 Current Status

- [x] MCP server created
- [x] Model wrapper with MPS support
- [x] Configuration prepared
- [x] Model downloaded (Qwen3-VL-8B-NSFW-Caption-V4.5)
- [x] Dependencies installed (mcp, torch, torchvision, transformers, Pillow, accelerate)
- [x] Tested end-to-end ✅ Working!

**Next**: Download Qwen3-VL-8B and complete Steps 1-6 above.
