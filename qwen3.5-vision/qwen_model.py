#!/usr/bin/env python3
"""
Qwen3.5-VL-9B Model Wrapper for Vision Tasks
"""

import os
from pathlib import Path
from typing import Optional
import torch
from PIL import Image
from transformers import Qwen3_5ForConditionalGeneration, AutoProcessor


class QwenVisionModel:
    """Wrapper for Qwen3.5-VL-9B vision model"""

    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize Qwen3.5-VL-9B model

        Args:
            model_path: Path to model files. If None, reads from MODEL_PATH env var.
        """
        self.model_path = model_path or os.getenv('MODEL_PATH', '/path/to/Qwen3.5-VL-9B')
        self.model = None
        self.processor = None
        self.device = "mps" if torch.backends.mps.is_available() else "cpu"

        print(f"[Qwen3.5Vision] Using device: {self.device}")
        print(f"[Qwen3.5Vision] Model path: {self.model_path}")

    def load_model(self):
        """Lazy load model on first use"""
        if self.model is not None:
            return

        print(f"[Qwen3.5Vision] Loading model from {self.model_path}...")

        try:
            # Load processor and model
            self.processor = AutoProcessor.from_pretrained(
                self.model_path,
                trust_remote_code=True
            )

            self.model = Qwen3_5ForConditionalGeneration.from_pretrained(
                self.model_path,
                torch_dtype=torch.float16,
                low_cpu_mem_usage=True,
                ignore_mismatched_sizes=True
            )

            # Move to MPS device manually (avoids device_map="auto" MPS bugs)
            self.model = self.model.to(self.device)

            print("[Qwen3.5Vision] Model loaded successfully!")

        except Exception as e:
            raise RuntimeError(f"Failed to load model: {e}")

    def describe_image(
        self,
        image_path: str,
        prompt: str = "Describe this image in detail.",
        max_length: int = 512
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

        # Load and preprocess image
        image = Image.open(image_path).convert("RGB")

        # Prepare inputs following official README pattern
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": image},
                    {"type": "text", "text": prompt}
                ]
            }
        ]

        # Process with model - following official pattern
        inputs = self.processor.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            return_dict=True,
            return_tensors="pt"
        )
        inputs = inputs.to(self.model.device)

        # Generate description
        generated_ids = self.model.generate(
            **inputs,
            max_new_tokens=max_length,
            do_sample=False,  # Use greedy decoding for more focused output
            temperature=None,  # Not used with do_sample=False
            top_p=None  # Not used with do_sample=False
        )

        # Trim input tokens from output
        generated_ids_trimmed = [
            out_ids[len(in_ids):] for in_ids, out_ids in zip(inputs.input_ids, generated_ids)
        ]

        # Decode output (preserve special tokens like <think> for reasoning)
        output_text = self.processor.batch_decode(
            generated_ids_trimmed,
            skip_special_tokens=False,  # Keep <think> tags for chain-of-thought reasoning
            clean_up_tokenization_spaces=False
        )[0]

        return output_text

    def unload_model(self):
        """Free up memory by unloading model"""
        if self.model is not None:
            del self.model
            del self.processor
            self.model = None
            self.processor = None
            torch.mps.empty_cache() if self.device == "mps" else torch.cuda.empty_cache()
            print("[Qwen3.5Vision] Model unloaded")
