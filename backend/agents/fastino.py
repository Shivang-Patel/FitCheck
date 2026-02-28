"""Fastino / Pioneer API Agent for LLM Inference."""

import os
import httpx

FASTINO_API_KEY = os.getenv("FASTINO_API_KEY", "")

async def chat_with_fastino(system_prompt: str, user_message: str) -> str:
    """Chat with Fastino's Pioneer API using Qwen3-32B."""
    if not FASTINO_API_KEY:
        return "Fastino API key not configured."
        
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                "https://api.pioneer.ai/inference",
                headers={
                    "X-API-Key": FASTINO_API_KEY,
                    "Content-Type": "application/json"
                },
                json={
                    "model_id": "base:Qwen/Qwen3-32B",
                    "task": "generate",
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message}
                    ],
                    "max_tokens": 1000
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                # Fastino Pioneer inference API usually returns a standard chat completion response format
                # We'll check for `choices` list first, or fallback to returning the whole response string to debug
                if "choices" in data and len(data["choices"]) > 0:
                    return data["choices"][0].get("message", {}).get("content", str(data))
                elif "message" in data:
                    return data.get("message", {}).get("content", str(data))
                elif "completion" in data:
                    return data.get("completion")
                else:
                    return str(data)  # Fallback if format is different
            else:
                return f"Pioneer API error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error communicating with Fastino API: {str(e)}"
