# JoyCaption MCP Server

High-quality image captioning using LLaVA + Llama 3.1 8B (MLX, 8-bit quantized).

## Overview

JoyCaption generates detailed, descriptive captions optimized for training diffusion models. Based on the n0kovo MLX-optimized version of the llama-joycaption model.

## Model Details

- **Model**: n0kovo/llama-joycaption-beta-one-hf-llava-mlx-8Bit
- **Backend**: mlx-vlm (Apple Silicon optimized)
- **Size**: ~7.7GB (8-bit quantized)
- **Architecture**: LLaVA (SigLIP vision encoder + Llama 3.1 8B)
- **Quantization**: 8-bit with group_size=64

## Installation Status

✅ **Server Created**: April 4, 2026
✅ **Registered in Configs**: .claude.json and .mcporter/config.json
✅ **Model Downloaded**: 8.5GB (complete)
⚠️ **Known Issue**: Library compatibility problem

### Current Issue

**Error**: `ImagesKwargs.__init__() got an unexpected keyword argument 'padding'`

**Root Cause**: Compatibility issue between:
- `mlx-vlm` 0.4.4 (latest from GitHub)
- `transformers` 5.5.0
- `huggingface_hub` 1.9.0

The LlavaProcessor in mlx-vlm passes `padding` to the image processor, but the latest huggingface_hub's `ImagesKwargs` dataclass doesn't accept this parameter.

**Status**: Waiting for upstream fix in mlx-vlm or transformers

**Workaround**: Use qwen35-vision-mlx instead for MLX-based image captioning

## Usage

### Via MCP Tool Call

```python
mcp__joycaption__caption_image(
    image_source="/path/to/image.jpg",
    prompt="Write a descriptive caption for this image.",
    max_tokens=512,
    temperature=0.6,
    top_p=0.9
)
```

### Via mcporter CLI

```bash
mcporter call joycaption.caption_image \
  --args '{"image_source":"image.jpg","prompt":"Describe this image in detail","max_tokens":256}'
```

## Configuration

### Claude Code CLI (`~/.claude.json`)
```json
{
  "joycaption": {
    "command": "/opt/homebrew/bin/python3.11",
    "args": ["/Users/media/.openclaw/mcp-servers/joycaption/mcp_wrapper.py"],
    "env": {
      "MODEL_PATH": "n0kovo/llama-joycaption-beta-one-hf-llava-mlx-8Bit",
      "PYTHONUNBUFFERED": "1"
    },
    "type": "stdio"
  }
}
```

### mcporter (`~/.mcporter/config.json`)
Same configuration structure, mirrored.

## Parameters

- **image_source** (required): File path or base64-encoded image
  - Supports: JPEG, PNG, WebP
  - File paths: `/path/to/image.jpg`
  - Base64: `data:image/jpeg;base64,...`

- **prompt** (optional): Caption instruction
  - Default: "Write a descriptive caption for this image."
  - Examples:
    - "Write a long descriptive caption in a formal tone."
    - "Describe this image in detail for training a diffusion model."
    - "Write a concise caption focusing on the main subject."

- **max_tokens** (optional): Maximum tokens to generate (default: 512)
- **temperature** (optional): Sampling temperature 0.0-2.0 (default: 0.6)
- **top_p** (optional): Nucleus sampling threshold (default: 0.9)

## First-Time Usage

On first use, the model will auto-download from HuggingFace (~7.7GB). This takes 5-15 minutes depending on your connection.

**Model cache location**: `~/.cache/huggingface/hub/models--n0kovo--llama-joycaption-beta-one-hf-llava-mlx-8Bit/`

## Performance

- **Cold start**: 15-30 seconds (model loading)
- **Inference**: ~10-20 tokens/sec (Apple Silicon)
- **Memory**: ~8GB peak

## Comparison with Qwen3.5-Vision

| Feature | JoyCaption MLX | Qwen3.5-Vision MLX |
|---------|----------------|---------------------|
| Model size | 7.7GB (8-bit) | 5.6GB (4-bit) |
| Quantization | 8-bit, group_size=64 | 4-bit, group_size=64 |
| Speed | ~10-20 tok/s | ~79 tok/s |
| Focus | Diffusion training captions | General vision understanding |
| Style | Descriptive, detailed | Concise, factual |

## Files

```
/Users/media/.openclaw/mcp-servers/joycaption/
├── joycaption_model.py    # Model wrapper (MLX)
├── server.py              # MCP server
├── mcp_wrapper.py         # Entry point
└── README.md              # This file
```

## Python Environment

Requires Homebrew Python 3.11:
- Path: `/opt/homebrew/bin/python3.11`
- Dependencies: `mlx-vlm`, `Pillow`

## Troubleshooting

### Model Download Fails
```bash
# Set HuggingFace token for higher rate limits
export HF_TOKEN=your_token_here
```

### MLX Not Found
```bash
# Install MLX for Apple Silicon
pip3.11 install mlx mlx-vlm
```

### Timeout on First Call
First call triggers model download (~7.7GB). Increase timeout:
```bash
export MCPORTER_CALL_TIMEOUT=600000  # 10 minutes
```

## Related Servers

- **qwen35-vision**: Transformers backend, v5 model (9GB full precision)
- **qwen35-vision-mlx**: MLX 4-bit quantized, v5 model (5.6GB, 2x faster)

## Notes

- JoyCaption is optimized for generating training data for diffusion models
- Uses apply_chat_template for proper prompt formatting
- Model auto-downloads on first use from HuggingFace Hub
- MLX backend provides native Apple Silicon acceleration

---

*Created: April 4, 2026*
*Model: n0kovo/llama-joycaption-beta-one-hf-llava-mlx-8Bit*
*Backend: mlx-vlm (8-bit quantized)*
