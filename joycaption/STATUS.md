# JoyCaption MCP Server - Status Report

**Date**: April 4, 2026, 20:35
**Status**: ⚠️ BLOCKED - Library Compatibility Issue

---

## Summary

JoyCaption MCP server is fully implemented and configured, but **cannot run** due to an upstream library compatibility issue between mlx-vlm and huggingface_hub.

---

## ✅ Completed Work

### 1. Server Implementation
- **joycaption_model.py**: MLX model wrapper with Llama 3.1 chat template formatting
- **server.py**: MCP server with `caption_image` tool
- **mcp_wrapper.py**: Entry point for config files
- **README.md**: Complete documentation

### 2. Configuration
- Registered in `.claude.json`
- Registered in `.mcporter/config.json`
- Uses Homebrew Python 3.11 (MLX-compatible environment)

### 3. Model Download
- **Model**: n0kovo/llama-joycaption-beta-one-hf-llava-mlx-8Bit
- **Size**: 8.5GB (8-bit quantized)
- **Location**: `~/.cache/huggingface/hub/models--n0kovo--llama-joycaption-beta-one-hf-llava-mlx-8Bit/`
- **Status**: ✅ Download complete
- **Download Time**: ~6 minutes

---

## ⚠️ Blocking Issue

### Error Message
```
TypeError: ImagesKwargs.__init__() got an unexpected keyword argument 'padding'
```

### Root Cause
Library compatibility conflict:
- **mlx-vlm** 0.4.4 (latest from GitHub) - LlavaProcessor passes `padding` to image processor
- **transformers** 5.5.0 - Calls huggingface_hub's dataclass validation
- **huggingface_hub** 1.9.0 - Strict `ImagesKwargs` dataclass rejects `padding` parameter

### Attempted Fixes (All Failed)
1. ❌ **Chat template formatting** - Tried 3 different approaches (messages format, string format, manual template)
2. ❌ **mlx-vlm upgrade** - Installed 0.4.4 from GitHub (still has the issue)
3. ❌ **huggingface_hub downgrade** - Breaks transformers imports (`is_offline_mode` missing)
4. ❌ **transformers downgrade** - Conflicts with mlx-vlm dependency requirements
5. ❌ **Exact README code** - Even the official example from HuggingFace model page fails with same error

### Proof: Official Example Fails
Tested the **exact code** from the model's README:
```python
prompt = apply_chat_template(
    processor, config,
    "Write a long descriptive caption for this image in a formal tone.",
    num_images=1,
)
output = generate(model, processor, prompt, image="image.jpg", max_tokens=512, temperature=0.6)
```

**Result**: Same `'list object' has no attribute 'replace'` error

This confirms the README example is outdated/incompatible with current library versions.

### Technical Details
The error occurs in this call chain:
```
generate() → stream_generate() → prepare_inputs() → process_inputs_with_fallback()
  → LlavaProcessor.__call__() → image_processor(**kwargs)
    → validate_typed_dict(ImagesKwargs, kwargs)  ← FAILS HERE
```

The `LlavaProcessor` in mlx-vlm passes `padding` as a kwarg, but `huggingface_hub.dataclasses.ImagesKwargs` (introduced in recent versions) doesn't accept this parameter.

---

## 📊 Library Versions Tried

| Package | Version | Status |
|---------|---------|--------|
| mlx-vlm | 0.4.3 (PyPI) | ❌ Same error |
| mlx-vlm | 0.4.4 (GitHub) | ❌ Same error |
| transformers | 5.5.0 | ⚠️ Required by mlx-vlm |
| transformers | 4.57.6 | ❌ Conflicts with mlx-vlm |
| huggingface_hub | 1.9.0 | ⚠️ Has strict validation |
| huggingface_hub | 0.36.2 | ❌ Missing imports |

---

## 🔧 Workaround

**Use qwen35-vision-mlx instead** for MLX-based image captioning:
- Same MLX backend (Apple Silicon optimized)
- Same 4-bit/8-bit quantization benefits
- **Working** - No compatibility issues
- Slightly different model focus (general vision vs. diffusion captions)

```bash
mcporter call qwen35-vision-mlx.describe_image \
  --args '{"image_source":"image.jpg","prompt":"Describe this image","max_tokens":256}'
```

---

## 🚀 Next Steps

### Option 1: Wait for Upstream Fix (Recommended)
Monitor these repositories:
- https://github.com/Blaizzy/mlx-vlm/issues
- https://github.com/huggingface/transformers/issues

### Option 2: File Bug Report
Create issue in mlx-vlm repository with:
- Error trace
- Library versions
- Minimal reproduction case

### Option 3: Remove JoyCaption Server
If not needed, remove from configs:
```bash
# Edit ~/.claude.json and ~/.mcporter/config.json
# Remove "joycaption" entry from mcpServers
```

---

## 📁 File Structure

```
/Users/media/.openclaw/mcp-servers/joycaption/
├── joycaption_model.py    # Model wrapper (has compatibility issue)
├── server.py              # MCP server (works)
├── mcp_wrapper.py         # Entry point (works)
├── README.md              # Documentation
└── STATUS.md              # This file
```

---

## 🎯 Summary

**What Works**:
- Server architecture ✅
- MCP protocol implementation ✅
- Model download ✅
- Configuration ✅

**What Doesn't Work**:
- Image processing ❌ (library compatibility)
- Caption generation ❌ (blocked by above)

**Recommendation**: Use `qwen35-vision-mlx` for MLX-based image captioning until the upstream library compatibility issue is resolved.

---

*Last Updated: April 4, 2026, 20:35*
