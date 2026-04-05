#!/usr/bin/env python3
"""
JoyCaption Model Wrapper using MLX
High-quality image captioning using LLaVA + Llama 3.1 8B
"""

import os
from pathlib import Path
from typing import Optional
from PIL import Image


class JoyCaptionModel:
    """Wrapper for JoyCaption MLX model"""

    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize JoyCaption model

        Args:
            model_path: HuggingFace model ID or local path
        """
        self.model_path = model_path or os.getenv(
            'MODEL_PATH',
            'n0kovo/llama-joycaption-beta-one-hf-llava-mlx-8Bit'
        )
        self.model = None
        self.processor = None
        self.config = None

        print(f"[JoyCaption] Model: {self.model_path}")
        print(f"[JoyCaption] Backend: mlx-vlm (8-bit quantized)")

    def load_model(self):
        """Lazy load model on first use"""
        if self.model is not None:
            return

        print(f"[JoyCaption] Loading model from {self.model_path}...")

        try:
            import mlx.core as mx
            from mlx_vlm import load
            from mlx_vlm.utils import load_config

            # Load model, processor, and config - EXACT format from README
            self.model, self.processor = load(self.model_path)
            self.config = load_config(self.model_path)

            print("[JoyCaption] Model loaded successfully!")
            print(f"[JoyCaption] Model size: ~7.7GB (8-bit quantized)")
            print(f"[JoyCaption] Optimized for: Descriptive image captioning")

        except Exception as e:
            raise RuntimeError(f"Failed to load JoyCaption model: {e}")

    def caption_image(
        self,
        image_path: str,
        prompt: str = "Write a descriptive caption for this image.",
        max_tokens: int = 512,
        temperature: float = 0.6,
        top_p: float = 0.9,
    ) -> str:
        """
        Generate caption for an image

        Args:
            image_path: Path to image file
            prompt: Caption instruction prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (0.0 = deterministic)
            top_p: Nucleus sampling threshold

        Returns:
            Generated caption text
        """
        # Lazy load model
        self.load_model()

        # Load image
        if not Path(image_path).exists():
            raise FileNotFoundError(f"Image not found: {image_path}")

        try:
            from mlx_vlm import generate
            from mlx_vlm.prompt_utils import apply_chat_template

            # EXACT code from HuggingFace README
            formatted_prompt = apply_chat_template(
                self.processor,
                self.config,
                prompt,  # Pass string directly as shown in README
                num_images=1,
            )

            # Generate caption - EXACT format from README
            output = generate(
                self.model,
                self.processor,
                formatted_prompt,
                image=image_path,
                max_tokens=max_tokens,
                temperature=temperature,
                top_p=top_p,
                verbose=False,
            )

            # Extract text from output
            if hasattr(output, 'text'):
                return output.text
            else:
                return str(output)

        except Exception as e:
            raise RuntimeError(f"Caption generation failed: {e}")

    def unload_model(self):
        """Free up memory by unloading model"""
        if self.model is not None:
            del self.model
            del self.processor
            del self.config
            self.model = None
            self.processor = None
            self.config = None
            print("[JoyCaption] Model unloaded")
