#!/usr/bin/env python3
"""Test if special tokens like <think> are preserved"""

import sys
from qwen_model import QwenVisionModel
from qwen_model_mlx import QwenVisionModelMLX

test_image = "/Users/media/Downloads/1000000116.jpg"
prompt = "Describe this image in detail."

print("=" * 80)
print("Testing Transformers version (current implementation)...")
print("=" * 80)
try:
    model = QwenVisionModel()
    result = model.describe_image(test_image, prompt, max_length=256)
    print(f"\nResult length: {len(result)} chars")
    print(f"Contains <think>: {'<think>' in result}")
    print(f"\nFirst 500 chars:\n{result[:500]}")
    model.unload_model()
except Exception as e:
    print(f"Error: {e}")

print("\n" + "=" * 80)
print("Testing MLX version...")
print("=" * 80)
try:
    model_mlx = QwenVisionModelMLX()
    result_mlx = model_mlx.describe_image(test_image, prompt, max_length=256)
    print(f"\nResult length: {len(result_mlx)} chars")
    print(f"Contains <think>: {'<think>' in result_mlx}")
    print(f"\nFirst 500 chars:\n{result_mlx[:500]}")
    model_mlx.unload_model()
except Exception as e:
    print(f"Error: {e}")
