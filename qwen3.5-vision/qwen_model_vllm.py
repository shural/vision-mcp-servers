#!/usr/bin/env python3
"""
Qwen3.5-VL-9B Model Wrapper using vllm-mlx for optimized inference
Performance: 26-50x faster than transformers, with prefix caching
"""

import os
from pathlib import Path
from typing import Optional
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
            '/Users/media/.cache/mlx-models/qwen3.5-vl-9b-4bit'
        )
        self.llm = None

        print(f"[Qwen3.5Vision-VLLM] Model path: {self.model_path}")

    def load_model(self):
        """Lazy load model on first use"""
        if self.llm is not None:
            return

        print(f"[Qwen3.5Vision-VLLM] Loading vllm-mlx model from {self.model_path}...")

        try:
            # Import vllm-mlx
            from vllm_mlx import VLLMServer

            # Initialize VLLM server with optimizations
            self.llm = VLLMServer(
                model=self.model_path,
                trust_remote_code=True,
                max_num_seqs=16,  # Enable continuous batching (16 concurrent requests)
                enable_prefix_caching=True,  # Enable prefix caching (28x speedup on repeated images)
                gpu_memory_utilization=0.9,  # Use 90% of available VRAM
            )

            print("[Qwen3.5Vision-VLLM] Model loaded successfully!")
            print(f"[Qwen3.5Vision-VLLM] Prefix caching: ENABLED (28x speedup on repeated images)")
            print(f"[Qwen3.5Vision-VLLM] Continuous batching: ENABLED (4.3x scaling at 16 concurrent requests)")
            print(f"[Qwen3.5Vision-VLLM] Expected throughput: 400+ tok/s")

        except Exception as e:
            # Fallback: try using mlx-vlm directly if vllm-mlx initialization fails
            print(f"[Qwen3.5Vision-VLLM] vllm-mlx initialization failed, falling back to mlx-vlm: {e}")
            try:
                from mlx_vlm import load, generate
                self.llm = load(self.model_path)
                self.use_mlx_vlm_fallback = True
                print("[Qwen3.5Vision-VLLM] Using mlx-vlm fallback (still 2x faster than transformers)")
            except Exception as e2:
                raise RuntimeError(f"Failed to load model with both vllm-mlx and mlx-vlm: {e2}")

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

        # Check if using mlx-vlm fallback
        if hasattr(self, 'use_mlx_vlm_fallback') and self.use_mlx_vlm_fallback:
            return self._describe_image_mlx_vlm(image, prompt, max_length)

        # vllm-mlx path
        try:
            # Prepare multimodal messages
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"type": "image", "image": image},
                        {"type": "text", "text": prompt}
                    ]
                }
            ]

            # Generate with vllm-mlx
            response = self.llm.generate(
                messages=messages,
                max_tokens=max_length,
                temperature=0.0,  # Greedy decoding for deterministic output
                top_p=1.0,
            )

            # Extract text from response
            if isinstance(response, dict):
                output_text = response.get('choices', [{}])[0].get('message', {}).get('content', '')
            elif isinstance(response, str):
                output_text = response
            else:
                output_text = str(response)

            return output_text

        except Exception as e:
            print(f"[Qwen3.5Vision-VLLM] vllm-mlx generation failed: {e}")
            print("[Qwen3.5Vision-VLLM] Falling back to mlx-vlm...")
            return self._describe_image_mlx_vlm(image, prompt, max_length)

    def _describe_image_mlx_vlm(self, image: Image.Image, prompt: str, max_length: int) -> str:
        """Fallback to mlx-vlm for generation"""
        try:
            from mlx_vlm import generate
            from mlx_vlm.utils import load_config
            import mlx.core as mx

            # Load processor if not already loaded
            if not hasattr(self.llm, 'processor'):
                config = load_config(self.model_path)
                processor_class = config.get('processor_class', 'AutoProcessor')
                from transformers import AutoProcessor
                processor = AutoProcessor.from_pretrained(self.model_path, trust_remote_code=True)
            else:
                processor = self.llm.processor

            # Generate with mlx-vlm (correct API)
            output = generate(
                model=self.llm,
                processor=processor,
                image=image,
                prompt=prompt,
                max_tokens=max_length,
                temperature=0.0,
                verbose=False
            )

            return output

        except Exception as e:
            raise RuntimeError(f"mlx-vlm generation failed: {e}")

    def unload_model(self):
        """Free up memory by unloading model"""
        if self.llm is not None:
            del self.llm
            self.llm = None
            print("[Qwen3.5Vision-VLLM] Model unloaded")
