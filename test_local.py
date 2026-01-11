#!/usr/bin/env python3
"""
Local test script for the datagen Runpod handler.
Run this to test the handler locally without Docker.

Usage:
    export API_KEY="your_openrouter_key"
    python test_local.py
"""

import json
import os
import sys

# Add current directory to path for local testing
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from handler import run_datagen


def main():
    api_key = os.environ.get("API_KEY")
    if not api_key:
        print("Error: API_KEY environment variable not set")
        print("Usage: API_KEY='your_openrouter_key' python test_local.py")
        sys.exit(1)

    # Test input
    test_input = {
        "model": "openai/gpt-4o-mini",
        "api_key": api_key,
        "prompts": [
            "What is 2 + 2? Answer with just the number.",
            "What is the capital of France? Answer with just the city name."
        ],
        "system": "You are a concise assistant. Give very brief answers.",
        "concurrent": 2
    }

    print("Running datagen with test input...")
    print(f"Model: {test_input['model']}")
    print(f"Prompts: {len(test_input['prompts'])}")
    print("-" * 50)

    try:
        result = run_datagen(test_input)
        
        print(f"\n✅ Success! Generated {result['count']} entries\n")
        print("Dataset:")
        print("-" * 50)
        
        for i, entry in enumerate(result["dataset"], 1):
            print(f"\n--- Entry {i} ---")
            print(json.dumps(entry, indent=2))
        
        print("\n" + "-" * 50)
        print("Raw JSONL output:")
        print(result["raw"])
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

