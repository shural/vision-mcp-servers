# Qwen3.5-Vision MCP Server

**Dual-Backend Vision Model Server for Apple Silicon**

## Quick Start

Two MCP servers, both always available:

```python
# Stable (Transformers) - Default choice
mcp__qwen35-vision__describe_image(
    image_source="/path/to/image.jpg",
    prompt="描述这张图片",
    max_length=256
)

# Fast (MLX) - 2x faster, 22% less memory
mcp__qwen35-vision-mlx__describe_image(
    image_source="/path/to/image.jpg",
    prompt="描述这张图片",
    max_length=256
)
```

## Backend Comparison

| Server | Backend | Speed | Memory | Use Case |
|--------|---------|-------|--------|----------|
| **`qwen35-vision`** | Transformers | Baseline | 9GB | Production (stable) |
| **`qwen35-vision-mlx`** | MLX | 2x faster | 7GB | High-performance |

## Performance Benchmarks

**Test**: 600x800 image, 256 token description

| Metric | Transformers | MLX | Improvement |
|--------|-------------|-----|-------------|
| Generation | ~35 tok/s | ~79 tok/s | **2.3x** |
| Prompt | ~50 tok/s | ~235 tok/s | **4.7x** |
| Cold start | 60-120s | 15-20s | **4-6x** |
| Memory | 9GB | 7GB | **22% less** |

## Usage Examples

### Via MCP Tool Call

```python
# Chinese prompt
result = mcp__qwen35-vision__describe_image(
    image_source="/tmp/photo.jpg",
    prompt="详细描述这张图片",
    max_length=512
)

# Short description with MLX (faster)
result = mcp__qwen35-vision-mlx__describe_image(
    image_source="/tmp/photo.jpg",
    prompt="一句话描述",
    max_length=50
)
```

### Via mcporter CLI

```bash
# Transformers
mcporter call qwen35-vision.describe_image \
  --args '{"image_source":"image.jpg","prompt":"描述","max_length":256}' \
  --timeout 180000

# MLX (2x faster)
mcporter call qwen35-vision-mlx.describe_image \
  --args '{"image_source":"image.jpg","prompt":"描述","max_length":256}' \
  --timeout 180000
```

## API Reference

### describe_image

**Parameters:**
- `image_source` (str, required): Path to image file or base64 data URI
- `image` (str, optional): Alias for `image_source`
- `prompt` (str, default: "Describe this image in detail."): Instruction prompt
- `max_length` (int, default: 1024): Maximum tokens to generate

**Returns:** String containing image description

**Supported formats:** JPG, PNG, WebP

## When to Use Which Backend?

### Use Transformers (`qwen35-vision`) when:
- ✅ Default production choice
- ✅ Maximum stability required
- ✅ Memory not constrained (9GB available)
- ✅ You already have the v5 model cached

### Use MLX (`qwen35-vision-mlx`) when:
- ✅ Need 2x faster inference
- ✅ Memory constrained (<9GB available)
- ✅ Batch processing or high throughput
- ✅ Apple Silicon optimization matters
- ✅ Repeated image processing (prefix caching)

## Technical Details

### Transformers Backend
- **Model**: nsfwvision-v5_qwen3.5-9b-sft
- **Python**: miniforge3 conda environment
- **Path**: `/Users/media/.cache/huggingface/hub/models--GitMylo--nsfwvision-v5_qwen3.5-9b-sft/...`
- **Library**: `transformers` + PyTorch
- **Device**: MPS (Apple Silicon GPU)

### MLX Backend
- **Model**: 4-bit quantized MLX conversion
- **Python**: Homebrew Python 3.11
- **Path**: `/Users/media/.cache/mlx-models/qwen3.5-vl-9b-4bit`
- **Library**: `mlx-vlm` 0.4.3
- **Quantization**: 4-bit affine mode (5.6GB vs 18GB)
- **Key fix**: Auto-formats prompts with vision tokens

## Troubleshooting

**Both backends tested and working ✅**

### Common Issues

**Q: Which backend should I use?**
A: Use Transformers by default. Switch to MLX when you need speed.

**Q: Can I use both simultaneously?**
A: Yes! They're independent MCP servers, can run in parallel.

**Q: Quality differences?**
A: Both use same model architecture. MLX is 4-bit quantized but quality is equivalent.

**Q: Why different Python versions?**
A: MLX requires Homebrew Python 3.11 (native libs). Transformers uses miniforge3 (conda).

## Configuration

Both pre-configured in:
- `/Users/media/.claude.json`
- `/Users/media/.mcporter/config.json`

No manual switching needed! Just call the appropriate tool.

## Documentation

- **README.md** - This file (quick reference)
- **STATUS.md** - Detailed status report with test results
- **BACKEND_SWITCHING.md** - Legacy manual switching guide
- **MIGRATION_PLAN.md** - Original research and planning

## License

Model: Qwen3.5-VL (Alibaba)
MCP Server: Custom implementation
