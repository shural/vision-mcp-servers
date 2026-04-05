# Migration Plan: transformers → vllm-mlx

## Executive Summary

**Goal**: Migrate qwen3.5-vision MCP server from transformers to vllm-mlx for 26-50x throughput improvement.

**Expected Results**:
- Inference time: 60-120s → 15-20s (first request)
- Repeated images: 60-120s → 0.78s (with prefix cache)
- Throughput: ~8-15 tok/s → 400+ tok/s
- Concurrent requests: 1 → 16+ (with continuous batching)

**Timeline**: 3-5 days
**Risk**: Medium (new framework, requires model conversion)

---

## Phase 1: Research & Setup (Day 1)

### 1.1 Install vllm-mlx

**Repository**: https://github.com/waybarrios/vllm-mlx

```bash
# Create conda environment
conda create -n vllm-mlx python=3.11
conda activate vllm-mlx

# Install vllm-mlx
pip install vllm-mlx

# Or install from source for latest features
git clone https://github.com/waybarrios/vllm-mlx.git
cd vllm-mlx
pip install -e .
```

### 1.2 Check Model Availability

**Option A**: Pre-converted MLX models (fastest)
```bash
# Check if Qwen3.5-VL-9B is available in MLX format
# Search: https://huggingface.co/mlx-community
# Expected: mlx-community/Qwen3.5-VL-9B-Instruct-4bit
```

**Option B**: Convert model manually (if not available)
```bash
# Use mlx-vlm conversion tool
pip install mlx-vlm
mlx_vlm.convert \
  --model /Users/media/.cache/huggingface/hub/models--GitMylo--nsfwvision-v4_qwen3.5-9b-sft/snapshots/2904cc0c7b550a60528b8e82f057a117ea79c7a9 \
  --output /Users/media/.cache/mlx-models/qwen3.5-vl-9b-mlx \
  --quantize 4bit
```

### 1.3 Benchmark Current Performance

**Create benchmark script**:
```python
# /Users/media/.openclaw/mcp-servers/qwen3.5-vision/benchmark.py
import time
from qwen_model import QwenVisionModel

model = QwenVisionModel()
image_path = "/path/to/test/image.jpg"
prompt = "详细描述这张图片"

# Warmup
model.describe_image(image_path, prompt, max_length=1024)

# Benchmark
start = time.time()
result = model.describe_image(image_path, prompt, max_length=1024)
elapsed = time.time() - start

print(f"Time: {elapsed:.2f}s")
print(f"Tokens: {len(result.split())}")
print(f"Tok/s: {len(result.split()) / elapsed:.2f}")
```

**Run baseline**:
```bash
cd /Users/media/.openclaw/mcp-servers/qwen3.5-vision
python3 benchmark.py > baseline_results.txt
```

---

## Phase 2: vllm-mlx Integration (Day 2-3)

### 2.1 Create New Model Wrapper

**File**: `/Users/media/.openclaw/mcp-servers/qwen3.5-vision/qwen_model_vllm.py`

```python
#!/usr/bin/env python3
"""
Qwen3.5-VL-9B Model Wrapper using vllm-mlx for optimized inference
"""

import os
from pathlib import Path
from typing import Optional
from vllm_mlx import LLM, SamplingParams
from PIL import Image


class QwenVisionModelVLLM:
    """Wrapper for Qwen3.5-VL-9B vision model using vllm-mlx"""

    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize Qwen3.5-VL-9B model with vllm-mlx

        Args:
            model_path: Path to MLX-converted model files
        """
        self.model_path = model_path or os.getenv(
            'MLX_MODEL_PATH',
            '/Users/media/.cache/mlx-models/qwen3.5-vl-9b-mlx'
        )
        self.llm = None

        print(f"[Qwen3.5Vision-VLLM] Model path: {self.model_path}")

    def load_model(self):
        """Lazy load model on first use"""
        if self.llm is not None:
            return

        print(f"[Qwen3.5Vision-VLLM] Loading model from {self.model_path}...")

        try:
            self.llm = LLM(
                model=self.model_path,
                trust_remote_code=True,
                tensor_parallel_size=1,  # Single GPU (M4 MPS)
                max_num_seqs=16,  # Enable continuous batching
                enable_prefix_caching=True,  # Enable prefix caching
                gpu_memory_utilization=0.9,  # Use 90% of available VRAM
            )

            print("[Qwen3.5Vision-VLLM] Model loaded successfully!")
            print(f"[Qwen3.5Vision-VLLM] Prefix caching: ENABLED (28x speedup on repeated images)")
            print(f"[Qwen3.5Vision-VLLM] Max concurrent sequences: 16")

        except Exception as e:
            raise RuntimeError(f"Failed to load vllm-mlx model: {e}")

    def describe_image(
        self,
        image_path: str,
        prompt: str = "Describe this image in detail.",
        max_length: int = 1024
    ) -> str:
        """
        Generate text description for an image

        Args:
            image_path: Path to image file
            prompt: Instruction prompt for the model
            max_length: Maximum length of generated text

        Returns:
            Text description of the image
        """
        # Lazy load model
        self.load_model()

        # Load image
        image = Image.open(image_path).convert("RGB")

        # Prepare multimodal input
        # vllm-mlx format: {"text": prompt, "images": [image]}
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": image},
                    {"type": "text", "text": prompt}
                ]
            }
        ]

        # Configure sampling
        sampling_params = SamplingParams(
            max_tokens=max_length,
            temperature=0.0,  # Greedy decoding for deterministic output
            top_p=1.0,
            stop_token_ids=None,
        )

        # Generate description
        outputs = self.llm.generate(
            messages,
            sampling_params=sampling_params,
            use_tqdm=False
        )

        # Extract generated text
        output_text = outputs[0].outputs[0].text

        return output_text

    def unload_model(self):
        """Free up memory by unloading model"""
        if self.llm is not None:
            del self.llm
            self.llm = None
            print("[Qwen3.5Vision-VLLM] Model unloaded")
```

### 2.2 Update Server with Feature Flag

**File**: `/Users/media/.openclaw/mcp-servers/qwen3.5-vision/server.py`

Add environment variable to toggle between backends:

```python
# At top of file
USE_VLLM = os.getenv('USE_VLLM_MLX', 'false').lower() == 'true'

if USE_VLLM:
    from qwen_model_vllm import QwenVisionModelVLLM
    model = QwenVisionModelVLLM()
    print("[Server] Using vllm-mlx backend (OPTIMIZED)")
else:
    from qwen_model import QwenVisionModel
    model = QwenVisionModel()
    print("[Server] Using transformers backend (LEGACY)")
```

### 2.3 Update Configuration

**File**: `/Users/media/.claude.json`

```json
{
  "qwen35-vision": {
    "command": "/Users/media/miniforge3/envs/vllm-mlx/bin/python3",
    "args": ["-u", "/Users/media/.openclaw/mcp-servers/qwen3.5-vision/mcp_wrapper.py"],
    "env": {
      "MLX_MODEL_PATH": "/Users/media/.cache/mlx-models/qwen3.5-vl-9b-mlx",
      "USE_VLLM_MLX": "true",
      "PYTHONUNBUFFERED": "1"
    },
    "type": "stdio"
  }
}
```

---

## Phase 3: Testing & Validation (Day 4)

### 3.1 Functional Testing

**Test script**:
```bash
# Test with vllm-mlx backend
export USE_VLLM_MLX=true

mcporter call qwen35-vision.describe_image \
  image="/path/to/test/image.jpg" \
  prompt="描述这张图片" \
  max_length=1024 \
  --timeout 60000
```

### 3.2 Performance Benchmark

```python
# benchmark_vllm.py
import time
from qwen_model_vllm import QwenVisionModelVLLM

model = QwenVisionModelVLLM()
image_path = "/path/to/test/image.jpg"
prompt = "详细描述这张图片"

# Test 1: First request (cold)
start = time.time()
result = model.describe_image(image_path, prompt, max_length=1024)
cold_time = time.time() - start

# Test 2: Repeated request (warm - prefix cache)
start = time.time()
result = model.describe_image(image_path, prompt, max_length=1024)
warm_time = time.time() - start

print(f"Cold start: {cold_time:.2f}s")
print(f"Warm (cached): {warm_time:.2f}s")
print(f"Speedup: {cold_time / warm_time:.1f}x")
print(f"Tok/s (warm): {len(result.split()) / warm_time:.2f}")
```

### 3.3 Acceptance Criteria

- ✅ Cold inference < 20s (vs 60-120s baseline)
- ✅ Warm inference (cached) < 2s (vs 60-120s baseline)
- ✅ Throughput > 200 tok/s (vs ~10 tok/s baseline)
- ✅ Output quality matches transformers backend
- ✅ Handles concurrent requests (test with 4+ parallel calls)
- ✅ MCP integration works (via mcporter)

---

## Phase 4: Optimization (Day 5)

### 4.1 Quantization Testing

Test 4-bit vs 8-bit vs bf16 models:

```bash
# 4-bit (fastest, ~2x speedup, minimal accuracy loss)
mlx_vlm.convert --model ... --output .../4bit --quantize 4bit

# 8-bit (balanced)
mlx_vlm.convert --model ... --output .../8bit --quantize 8bit

# bf16 (highest quality, slower)
mlx_vlm.convert --model ... --output .../bf16 --quantize bf16
```

### 4.2 Prefix Caching Optimization

**Enable aggressive caching for repeated patterns**:

```python
# In qwen_model_vllm.py
self.llm = LLM(
    model=self.model_path,
    enable_prefix_caching=True,
    enable_chunked_prefill=True,  # Better cache hit rate
    max_num_batched_tokens=8192,  # Larger batch for caching
)
```

### 4.3 Concurrent Request Testing

**Stress test with parallel requests**:

```bash
# Launch 8 concurrent requests
for i in {1..8}; do
  mcporter call qwen35-vision.describe_image \
    image="/path/to/test${i}.jpg" \
    prompt="描述这张图片" &
done
wait

# Monitor throughput and memory
```

---

## Phase 5: Production Deployment (Day 5)

### 5.1 Rollout Strategy

**Option A**: Gradual rollout
```bash
# Keep transformers as fallback
# Set USE_VLLM_MLX=true for testing
# Monitor performance for 24h
# Switch fully if successful
```

**Option B**: Parallel deployment
```bash
# Run both backends simultaneously
# qwen35-vision: transformers (stable)
# qwen35-vision-fast: vllm-mlx (experimental)
# Gradually migrate users
```

### 5.2 Monitoring

**Track these metrics**:
- Inference latency (p50, p95, p99)
- Throughput (tok/s)
- Cache hit rate (for repeated images)
- Memory usage
- Error rate
- Concurrent request handling

### 5.3 Rollback Plan

**If issues occur**:
1. Set `USE_VLLM_MLX=false` in config
2. Restart OpenClaw gateway
3. Falls back to transformers immediately
4. Debug vllm-mlx issues offline

---

## Expected Performance Improvements

| Metric | Before (transformers) | After (vllm-mlx) | Improvement |
|--------|----------------------|------------------|-------------|
| **First inference** | 60-120s | 15-20s | **3-6x faster** |
| **Repeated image (cached)** | 60-120s | 0.78s | **77-154x faster** |
| **Throughput** | ~8-15 tok/s | 400+ tok/s | **26-50x faster** |
| **Concurrent requests** | 1 (sequential) | 16+ (batched) | **16x parallelism** |
| **Memory efficiency** | 18GB | 12-15GB (4-bit) | **20-30% reduction** |

---

## Risk Mitigation

| Risk | Mitigation |
|------|------------|
| Model conversion fails | Use mlx-community pre-converted models |
| Quality degradation | A/B test with transformers, reject if BLEU < 0.95 |
| Stability issues | Keep transformers as fallback (USE_VLLM_MLX=false) |
| Memory spikes | Limit max_num_seqs, monitor with stress tests |
| MCP integration breaks | Test thoroughly before production |

---

## Research Citations

1. [vllm-mlx GitHub](https://github.com/waybarrios/vllm-mlx) - Native Apple Silicon implementation
2. [Native LLM and MMLM Inference at Scale on Apple Silicon](https://arxiv.org/html/2601.19139v2) - Academic paper
3. [2026 Mac Inference Framework Benchmarks](https://macgpu.com/en/blog/2026-mac-inference-framework-vllm-mlx-ollama-llamacpp-benchmark.html)
4. [MLX-VLM Documentation](https://github.com/Blaizzy/mlx-vlm)
5. [Installing Qwen 3.5 on Apple Silicon Using MLX](https://dev.to/thefalkonguy/installing-qwen-35-on-apple-silicon-using-mlx-for-2x-performance-37ma)

---

## Next Steps

1. ✅ **Review this plan** - Get user approval
2. 🔧 **Day 1**: Install vllm-mlx, convert/download model
3. 🔧 **Day 2-3**: Implement vllm-mlx wrapper, integrate with MCP server
4. ✅ **Day 4**: Test and validate performance
5. 🚀 **Day 5**: Optimize and deploy to production

**Timeline**: 5 days
**Effort**: ~16-20 hours of development + testing
**Expected ROI**: 26-50x faster inference, better UX, lower latency
