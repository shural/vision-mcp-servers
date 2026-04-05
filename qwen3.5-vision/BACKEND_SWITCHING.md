# Qwen3.5-Vision Backend Switching Guide

## Current Status

✅ **Transformers + V5 Model** (Stable, Default)
✅ **MLX Backend** (Working, 2x faster, requires manual switch)

## Backend Comparison

| Backend | Speed | Memory | Python | Status |
|---------|-------|--------|--------|--------|
| **Transformers** | Baseline | 9GB | miniforge3 | ✅ Production |
| **MLX** | 2x faster | 7GB | Homebrew 3.11 | ✅ Tested, works |

## Quick Switch to MLX

**Step 1: Update both config files**

Edit `/Users/media/.claude.json`:
```json
"qwen35-vision": {
  "command": "/opt/homebrew/bin/python3.11",  // Changed from miniforge3
  "env": {
    "USE_VLLM_MLX": "true"  // Changed from "false"
  }
}
```

Edit `/Users/media/.mcporter/config.json`:
```json
"qwen35-vision": {
  "command": "/opt/homebrew/bin/python3.11",  // Changed from miniforge3
  "env": {
    "USE_VLLM_MLX": "true"  // Changed from "false"
  }
}
```

**Step 2: Restart MCP server**
- Claude Code CLI: Restart the session
- OpenClaw: Reload gateway or restart affected agents

## Quick Switch Back to Transformers

Revert the changes above:
```json
"command": "/Users/media/miniforge3/bin/python3",
"USE_VLLM_MLX": "false"
```

## Technical Details

### Transformers Backend
- **Model**: `nsfwvision-v5_qwen3.5-9b-sft`
- **Path**: `/Users/media/.cache/huggingface/hub/models--GitMylo--nsfwvision-v5_qwen3.5-9b-sft/snapshots/12b7d2496be3c2ce69387ebfd5f351d710f15c1f`
- **Library**: `transformers` + `torch`
- **Performance**: ~30-40 tok/s
- **Python**: miniforge3 (conda)

### MLX Backend
- **Model**: MLX-converted 4-bit quantized
- **Path**: `/Users/media/.cache/mlx-models/qwen3.5-vl-9b-4bit`
- **Library**: `mlx-vlm` 0.4.3
- **Performance**: ~79 tok/s generation, ~235 tok/s prompt processing
- **Python**: Homebrew Python 3.11
- **Memory**: 7GB peak (vs 9GB for Transformers)

### Key Fix for MLX

The prompt must include vision tokens:
```python
formatted_prompt = f"<|vision_start|><|image_pad|><|vision_end|>{user_prompt}"
```

This is automatically handled by `qwen_model_mlx.py`.

## Why MLX Needs Different Python

- MLX requires Apple Silicon native libraries (`libmlx.dylib`)
- Homebrew Python 3.11 has proper MLX installation
- miniforge3's MLX installation is incomplete (missing dylib)
- Attempting to reinstall in miniforge3 causes dependency conflicts with moshi

## Testing

**Test Transformers backend:**
```bash
mcporter call qwen35-vision.describe_image \
  --args '{"image_source":"/path/to/image.jpg","prompt":"简短描述这张图片","max_length":256}' \
  --timeout 180000
```

**Test MLX backend** (after switching):
```bash
# Same command - backend is transparent to MCP clients
mcporter call qwen35-vision.describe_image \
  --args '{"image_source":"/path/to/image.jpg","prompt":"简短描述这张图片","max_length":256}' \
  --timeout 180000
```

Expected MLX output includes:
- Generation speed: ~79 tok/s
- Total tokens: ~700-800 for a 256-token response
- Peak memory: ~7GB

## Current Configuration

**Both backends configured and ready:**
- Default: Transformers (USE_VLLM_MLX=false, miniforge3)
- MLX ready: Just change 2 env vars in configs

**Environment variables:**
- `MODEL_PATH`: Transformers model path
- `MLX_MODEL_PATH`: MLX model path (set in configs)
- `USE_VLLM_MLX`: "true" for MLX, "false" for Transformers

## Troubleshooting

**MLX: "Image features and image tokens do not match"**
- Fixed! The wrapper now auto-formats prompts with vision tokens
- If you see this, check that `qwen_model_mlx.py` has the fix (lines 77-78)

**MLX: "No module named 'mlx_vlm'"**
- Use Homebrew Python: `/opt/homebrew/bin/python3.11`
- Verify: `python3.11 -c "import mlx_vlm; print('OK')"`

**Transformers: OOM (Out of Memory)**
- Model requires ~9GB
- MLX uses only 7GB - switch to MLX backend

## Performance Benchmarks

**Transformers Backend:**
- First inference: ~60-120s (cold start)
- Subsequent: ~30-40 tok/s

**MLX Backend:**
- First inference: ~15-20s (cold start, 3-4x faster)
- Prompt processing: 235 tok/s (5-6x faster)
- Generation: 79 tok/s (2x faster)
- Repeated images: Near-instant with prefix caching

## Migration History

1. **Original**: Transformers v4 model
2. **Attempted**: vllm-mlx (failed - API incompatibility)
3. **Reverted**: Transformers v5 model (stable)
4. **Fixed**: MLX with correct vision token formatting
5. **Current**: Dual-backend support, Transformers default
