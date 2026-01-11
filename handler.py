"""
Runpod Serverless Handler for datagen
https://github.com/TeichAI/datagen

This handler accepts requests to generate JSONL datasets using the datagen CLI.
"""

import json
import os
import subprocess
import tempfile
import runpod


def run_datagen(job_input: dict) -> dict:
    """
    Run datagen CLI with the provided configuration.
    
    Expected input:
    {
        "model": "openai/gpt-4o-mini",  # Required: model name
        "prompts": ["prompt1", "prompt2", ...],  # Required: array of prompts
        "api_key": "your_openrouter_key",  # Required: OpenRouter API key
        "system": "optional system prompt",  # Optional: system prompt
        "store_system": true,  # Optional: store system in output (default true)
        "concurrent": 5,  # Optional: concurrent requests (default 1)
        "api": "https://openrouter.ai/api/v1",  # Optional: API base URL
        "reasoning_effort": "medium",  # Optional: reasoning effort level
        "timeout": 60000,  # Optional: timeout in ms
        "openrouter": {  # Optional: OpenRouter specific settings
            "provider": "anthropic,openai",  # comma-separated providers
            "provider_sort": "throughput"  # price|throughput|latency
        }
    }
    
    Returns:
    {
        "dataset": [...],  # Array of JSONL entries (parsed)
        "raw": "...",  # Raw JSONL string
        "count": 10  # Number of entries generated
    }
    """
    
    # Validate required fields
    if "model" not in job_input:
        raise ValueError("Missing required field: 'model'")
    if "prompts" not in job_input:
        raise ValueError("Missing required field: 'prompts'")
    if "api_key" not in job_input:
        raise ValueError("Missing required field: 'api_key'")
    
    prompts = job_input["prompts"]
    if not isinstance(prompts, list) or len(prompts) == 0:
        raise ValueError("'prompts' must be a non-empty array of strings")
    
    # Create temporary files for prompts and output
    with tempfile.TemporaryDirectory() as tmpdir:
        prompts_file = os.path.join(tmpdir, "prompts.txt")
        output_file = os.path.join(tmpdir, "dataset.jsonl")
        
        # Write prompts to file (each prompt on a new line)
        with open(prompts_file, "w", encoding="utf-8") as f:
            for prompt in prompts:
                # Escape newlines within prompts to keep one prompt per line
                escaped_prompt = prompt.replace("\n", "\\n")
                f.write(escaped_prompt + "\n")
        
        # Build datagen command
        cmd = [
            "datagen",
            "--model", job_input["model"],
            "--prompts", prompts_file,
            "--out", output_file,
            "--no-progress"  # Disable progress bar for serverless
        ]
        
        # Add optional parameters
        if "system" in job_input and job_input["system"]:
            cmd.extend(["--system", job_input["system"]])
        
        if "store_system" in job_input:
            cmd.extend(["--store-system", str(job_input["store_system"]).lower()])
        
        if "concurrent" in job_input:
            cmd.extend(["--concurrent", str(job_input["concurrent"])])
        
        if "api" in job_input:
            cmd.extend(["--api", job_input["api"]])
        
        if "reasoning_effort" in job_input:
            cmd.extend(["--reasoningEffort", job_input["reasoning_effort"]])
        
        if "timeout" in job_input:
            cmd.extend(["--timeout", str(job_input["timeout"])])
        
        # OpenRouter specific options
        openrouter_opts = job_input.get("openrouter", {})
        if "provider" in openrouter_opts:
            cmd.extend(["--openrouter.provider", openrouter_opts["provider"]])
        if "provider_sort" in openrouter_opts:
            cmd.extend(["--openrouter.providerSort", openrouter_opts["provider_sort"]])
        
        # Set environment variables
        env = os.environ.copy()
        env["API_KEY"] = job_input["api_key"]
        env["DATAGEN_DISABLE_UPDATE_CHECK"] = "1"  # Disable update check in serverless
        
        # Run datagen
        try:
            result = subprocess.run(
                cmd,
                env=env,
                capture_output=True,
                text=True,
                timeout=job_input.get("timeout", 300000) / 1000 + 60  # Add buffer to CLI timeout
            )
            
            if result.returncode != 0:
                error_msg = result.stderr or result.stdout or "Unknown error"
                raise RuntimeError(f"datagen failed with exit code {result.returncode}: {error_msg}")
            
        except subprocess.TimeoutExpired:
            raise RuntimeError("datagen timed out")
        
        # Read the output file
        if not os.path.exists(output_file):
            raise RuntimeError("datagen did not produce output file")
        
        with open(output_file, "r", encoding="utf-8") as f:
            raw_output = f.read()
        
        # Parse JSONL into array
        dataset = []
        for line in raw_output.strip().split("\n"):
            if line.strip():
                try:
                    dataset.append(json.loads(line))
                except json.JSONDecodeError:
                    # Include raw line if it can't be parsed
                    dataset.append({"raw": line})
        
        return {
            "dataset": dataset,
            "raw": raw_output,
            "count": len(dataset)
        }


def handler(job):
    """
    Runpod serverless handler entry point.
    """
    job_input = job.get("input", {})
    
    try:
        result = run_datagen(job_input)
        return result
    except ValueError as e:
        # Input validation errors
        return {"error": str(e), "type": "validation_error"}
    except RuntimeError as e:
        # Runtime/execution errors
        return {"error": str(e), "type": "runtime_error"}
    except Exception as e:
        # Unexpected errors
        return {"error": str(e), "type": "unexpected_error"}


# Start the Runpod serverless worker
runpod.serverless.start({"handler": handler})

