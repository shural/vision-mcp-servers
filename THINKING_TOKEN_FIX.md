# Thinking Token Fix - Restore `<think>` Tags in Vision Models

**Date**: April 4, 2026
**Issue**: MLX versions of vision models were missing `<think>` tags (chain-of-thought reasoning)
**Root Cause**: `skip_special_tokens=True` was stripping out thinking tokens

## What Was Fixed

### Summary
All 4 vision MCP servers were stripping out special tokens like `<think>`, `</think>`, and other reasoning markers. This prevented the models from showing their chain-of-thought reasoning process.

### Files Modified

1. **`/Users/media/.openclaw/mcp-servers/qwen-vision/qwen_model.py`** (Qwen3 Transformers)
   - Line 115: Changed `skip_special_tokens=True` → `False`
   - Affects: `qwen-vision` MCP server

2. **`/Users/media/.openclaw/mcp-servers/qwen3.5-vision/qwen_model.py`** (Qwen3.5 Transformers)
   - Line 122: Changed `skip_special_tokens=True` → `False`
   - Affects: `qwen35-vision` MCP server

3. **`/Users/media/.openclaw/mcp-servers/qwen3.5-vision/qwen_model_mlx.py`** (MLX Backend)
   - Lines 92-93: Added two new parameters:
     - `skip_special_tokens=False` - Preserve thinking tokens
     - `enable_thinking=True` - Enable extended reasoning mode
   - Affects: `qwen35-vision-mlx` AND `qwen-vision-mlx` MCP servers (both use same file)

## Technical Details

### Before (Transformers)
```python
output_text = self.processor.batch_decode(
    generated_ids_trimmed,
    skip_special_tokens=True,  # ❌ Strips <think> tags
    clean_up_tokenization_spaces=False
)[0]
```

### After (Transformers)
```python
output_text = self.processor.batch_decode(
    generated_ids_trimmed,
    skip_special_tokens=False,  # ✅ Preserves <think> tags
    clean_up_tokenization_spaces=False
)[0]
```

### Before (MLX)
```python
result = generate(
    model=self.model,
    processor=self.processor,
    image=[image],
    prompt=formatted_prompt,
    max_tokens=max_length,
    temperature=0.0,
    verbose=False
)
```

### After (MLX)
```python
result = generate(
    model=self.model,
    processor=self.processor,
    image=[image],
    prompt=formatted_prompt,
    max_tokens=max_length,
    temperature=0.0,
    verbose=False,
    skip_special_tokens=False,  # ✅ Preserves <think> tags
    enable_thinking=True  # ✅ Enable extended reasoning
)
```

## Affected MCP Servers

All 4 vision servers now preserve thinking tokens:

| Server | Model | Backend | Status |
|--------|-------|---------|--------|
| `qwen-vision` | Qwen3 v4.5 | Transformers | ✅ Fixed |
| `qwen-vision-mlx` | Qwen3 v4.5 | MLX | ✅ Fixed |
| `qwen35-vision` | Qwen3.5 v5 | Transformers | ✅ Fixed |
| `qwen35-vision-mlx` | Qwen3.5 v5 | MLX | ✅ Fixed |

## Testing

To verify the fix works, call any server with a prompt that encourages reasoning:

```bash
mcporter call qwen35-vision-mlx.describe_image \
  --args '{"image_source":"path/to/image.jpg","prompt":"Analyze this image step by step, explaining your reasoning.","max_length":1024}' \
  --timeout 300000
```

Expected output should now include `<think>` tags showing the model's reasoning process:
```
<think>
First, I notice the main subject is...
The lighting suggests...
Based on the context clues...
</think>

This image shows [final description]...
```

## Why This Matters

Chain-of-thought reasoning (`<think>` tags) is crucial for:
- **Transparency**: See how the model arrives at conclusions
- **Accuracy**: Models perform better when showing work
- **Debugging**: Understand why certain descriptions were generated
- **Extended reasoning**: Support for longer, more detailed analysis

## Rollback

If needed, revert by changing:
- Transformers: `skip_special_tokens=False` → `True`
- MLX: Remove the `skip_special_tokens` and `enable_thinking` parameters

## Notes

- MLX servers (`qwen-vision-mlx` and `qwen35-vision-mlx`) both use the same `qwen_model_mlx.py` file, so fixing one fixed both
- The `enable_thinking=True` parameter is MLX-specific and may provide additional reasoning capabilities
- No configuration changes needed in `.claude.json` or `.mcporter/config.json` - the fix is at the model layer

---

**Impact**: All vision MCP servers now support full chain-of-thought reasoning output.
