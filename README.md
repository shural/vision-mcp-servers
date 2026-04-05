# Vision MCP Servers

MCP (Model Context Protocol) servers for vision-language models on Apple Silicon.

## Overview

This repository contains MCP servers for running Qwen vision models locally with optimal performance on Apple Silicon. All servers support both full-precision (Transformers) and quantized (MLX) backends.

## Available Servers

| Server | Model | Backend | Size | Speed | Status |
|--------|-------|---------|------|-------|--------|
| **qwen-vision** | Qwen3 v4.5 | Transformers | 18GB | Baseline | ✅ Working |
| **qwen-vision-mlx** | Qwen3 v4.5 | MLX | 5.4GB | 2x faster | ✅ Working |
| **qwen35-vision** | Qwen3.5 v5 | Transformers | 18GB | Baseline | ✅ Working |
| **qwen35-vision-mlx** | Qwen3.5 v5 | MLX | 5.6GB | 2x faster | ✅ Working |
| **joycaption** | JoyCaption | MLX | 8.5GB | N/A | ⚠️ Blocked |

## Features

- ✅ **Chain-of-thought reasoning** - Preserves `<think>` tags showing model reasoning
- ✅ **Apple Silicon optimized** - MLX backend with 2x speedup
- ✅ **4-bit quantization** - Reduce memory from 18GB to ~5GB
- ✅ **Multiple model versions** - Qwen3 (v4.5) and Qwen3.5 (v5)
- ✅ **Base64 image support** - Direct image data or file paths
- ✅ **Configurable output length** - Up to 2048 tokens

## Quick Start

### Installation

1. **Install dependencies**:
   ```bash
   # For Transformers backend
   pip install torch transformers pillow

   # For MLX backend (Apple Silicon only)
   pip install mlx mlx-vlm pillow
   ```

2. **Download models** (or they'll auto-download on first use):
   ```bash
   # Qwen3.5 v5 (recommended)
   huggingface-cli download GitMylo/nsfwvision-v5_qwen3.5-9b-sft

   # Qwen3 v4.5
   huggingface-cli download monkeyslikebananas/Qwen3-VL-8B-NSFW-Caption-V4.5
   ```

3. **Convert to MLX** (optional, for 2x speedup):
   ```bash
   python -m mlx_vlm.convert \
     --hf-path GitMylo/nsfwvision-v5_qwen3.5-9b-sft \
     -q \
     --q-bits 4 \
     --mlx-path ~/.cache/mlx-models/qwen3.5-vl-9b-v5-4bit
   ```

### Configuration

Add to your `~/.claude.json` or `.mcporter/config.json`:

```json
{
  "mcpServers": {
    "qwen35-vision-mlx": {
      "command": "/opt/homebrew/bin/python3.11",
      "args": ["-u", "/path/to/qwen3.5-vision/mcp_wrapper.py"],
      "env": {
        "MODEL_PATH": "~/.cache/mlx-models/qwen3.5-vl-9b-v5-4bit",
        "USE_VLLM_MLX": "true",
        "PYTHONUNBUFFERED": "1"
      }
    }
  }
}
```

### Usage

**Via mcporter CLI**:
```bash
mcporter call qwen35-vision-mlx.describe_image \
  --args '{"image_source":"photo.jpg","prompt":"Describe this image","max_length":512}' \
  --timeout 300000
```

**Via Claude Code MCP**:
```python
mcp__qwen35_vision_mlx__describe_image(
    image_source="photo.jpg",
    prompt="Describe this image in detail.",
    max_length=1024
)
```

## Chain-of-Thought Reasoning

All servers now preserve `<think>` tags showing the model's reasoning process:

```
<think>
First, I notice the main subject is a cat sitting on a windowsill.
The lighting suggests it's daytime, with natural light coming from the left.
The cat appears to be looking outside, suggesting it's watching something.
The background shows trees, indicating an outdoor view.
</think>

This image shows a domestic cat perched on a windowsill, gazing out at a
tree-filled landscape during daytime. The natural lighting creates a peaceful,
contemplative atmosphere...
```

See [THINKING_TOKEN_FIX.md](THINKING_TOKEN_FIX.md) for technical details.

## Performance

Based on testing with a 1080p image:

| Server | Load Time | Generation Speed | Memory Usage |
|--------|-----------|------------------|--------------|
| qwen-vision | ~90s | ~35 tok/s | ~9GB |
| qwen-vision-mlx | ~20s | ~70 tok/s | ~7GB |
| qwen35-vision | ~90s | ~35 tok/s | ~9GB |
| qwen35-vision-mlx | ~20s | ~79 tok/s | ~7GB |

**Recommendation**: Use MLX backends on Apple Silicon for 2x speedup with minimal quality loss.

## Model Comparison

### Qwen3 (v4.5) vs Qwen3.5 (v5)

| Aspect | Qwen3 v4.5 | Qwen3.5 v5 |
|--------|-----------|------------|
| Base Model | Qwen3-VL 8B | Qwen3.5-VL 9B |
| Parameters | 8B | 9B |
| Quality | Good | Better |
| Recommended | Legacy | ✅ Current |

### Transformers vs MLX

| Aspect | Transformers | MLX |
|--------|-------------|-----|
| Platform | Cross-platform | Apple Silicon only |
| Speed | Baseline | 2x-5x faster |
| Memory | 18GB | 5.4-5.6GB |
| Precision | Full (float16) | 4-bit quantized |
| Quality | 100% | ~98-99% |

## Troubleshooting

**Server timeout on first call?**
- MLX servers need 15-20s cold start to load models
- Use `--timeout 300000` (5 minutes) for first call
- Subsequent calls are fast

**Out of memory?**
- Use MLX versions (5-6GB instead of 18GB)
- Close other apps
- Reduce `max_length` parameter

**Library compatibility issues?**
- JoyCaption is blocked due to mlx-vlm + transformers incompatibility
- Use qwen35-vision-mlx as alternative

## Known Issues

- **JoyCaption**: Blocked by library bug (see [joycaption/STATUS.md](joycaption/STATUS.md))
- **Transformers OOM**: Use MLX versions if experiencing memory issues
- **First call timeout**: Increase timeout for cold start

## Development

**Project Structure**:
```
mcp-servers/
├── qwen-vision/              # Qwen3 v4.5 Transformers
├── qwen3.5-vision/           # Shared codebase for v5
│   ├── qwen_model.py         # Transformers backend
│   ├── qwen_model_mlx.py     # MLX backend
│   ├── mcp_wrapper.py        # Entry point
│   └── server.py             # MCP server
├── joycaption/               # JoyCaption (blocked)
└── VISION_SERVERS_SUMMARY.md # Detailed comparison
```

## Contributing

Contributions welcome! Please:
1. Test changes with both Transformers and MLX backends
2. Update documentation
3. Add tests for new features

## License

MIT

## Credits

- **Models**: Qwen Team, monkeyslikebananas, GitMylo
- **MLX**: Apple MLX team
- **MCP Protocol**: Anthropic

---

**Last Updated**: April 5, 2026
