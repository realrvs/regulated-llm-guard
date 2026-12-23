"""
Download and cache Prompt Guard 2 model.

Run: python -m server.download_prompt_guard
"""

import os


def download():
    """Download Prompt Guard 2 model to cache directory."""
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    model_name = "facebook/prompt-guard-86m"
    cache_dir = os.environ.get("TRANSFORMERS_CACHE", "./models")

    print(f"Downloading {model_name} to {cache_dir}...")

    AutoTokenizer.from_pretrained(model_name, cache_dir=cache_dir)
    AutoModelForSequenceClassification.from_pretrained(
        model_name, cache_dir=cache_dir
    )

    print("Done! Model cached in:", cache_dir)

if __name__ == "__main__":
    download()
