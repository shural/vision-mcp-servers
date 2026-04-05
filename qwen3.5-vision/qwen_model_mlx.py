#!/usr/bin/env python3
"""
Qwen3.5-VL-9B Model Wrapper using mlx-vlm (simpler, more reliable)
Performance: 2x faster than transformers, native Apple Silicon optimization
"""

import os
from pathlib import Path
from typing import Optional
from PIL import Image


class QwenVisionModelMLX:
    """Wrapper for Qwen3.5-VL-9B vision model using mlx-vlm"""

    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize Qwen3.5-VL-9B model with mlx-vlm

        Args:
            model_path: Path to MLX-converted model files
        """
        self.model_path = model_path or os.getenv(
            'MLX_MODEL_PATH',
            '/Users/media/.cache/mlx-models/qwen3.5-vl-9b-4bit'
        )
        self.model = None
        self.processor = None

        print(f"[Qwen3.5Vision-MLX] Model path: {self.model_path}")
        print(f"[Qwen3.5Vision-MLX] Backend: mlx-vlm (native Apple Silicon)")

    def load_model(self):
        """Lazy load model on first use"""
        if self.model is not None:
            return

        print(f"[Qwen3.5Vision-MLX] Loading MLX model from {self.model_path}...")

        try:
            from mlx_vlm import load

            # Load model and processor
            self.model, self.processor = load(self.model_path)

            print("[Qwen3.5Vision-MLX] Model loaded successfully!")
            print(f"[Qwen3.5Vision-MLX] Model size: ~5.6GB (4-bit quantized)")
            print(f"[Qwen3.5Vision-MLX] Expected speedup: 2x faster than transformers")

        except Exception as e:
            raise RuntimeError(f"Failed to load MLX model: {e}")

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

        try:
            from mlx_vlm import generate

            # Format prompt with vision tokens (required for Qwen3.5-VL)
            # The model expects: <|vision_start|><|image_pad|><|vision_end|>[user prompt]
            formatted_prompt = f"<|vision_start|><|image_pad|><|vision_end|>{prompt}"

            # Generate with mlx-vlm (expects list of images)
            result = generate(
                model=self.model,
                processor=self.processor,
                image=[image],  # Pass as list
                prompt=formatted_prompt,
                max_tokens=max_length,
                temperature=0.0,
                verbose=False,
                skip_special_tokens=False,  # Keep <think> tags for chain-of-thought reasoning
                enable_thinking=True  # Enable thinking mode for extended reasoning
            )

            # Extract text from GenerationResult
            if hasattr(result, 'text'):
                return result.text
            else:
                return str(result)

        except Exception as e:
            raise RuntimeError(f"MLX generation failed: {e}")

    def unload_model(self):
        """Free up memory by unloading model"""
        if self.model is not None:
            del self.model
            del self.processor
            self.model = None
            self.processor = None
            print("[Qwen3.5Vision-MLX] Model unloaded")
