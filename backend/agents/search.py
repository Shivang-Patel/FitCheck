"""Tavily + Yutori search agents for fashion trends and deals."""

import os
import httpx
from agents.fastino import chat_with_fastino

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "")
YUTORI_API_KEY = os.getenv("YUTORI_API_KEY", "")


async def search_fashion_trends(query: str = None, user_profile: dict = None, max_results: int = 5) -> dict:
    """Search for latest fashion trends using Tavily."""
    gender_context = ""
    if user_profile and user_profile.get("gender"):
        gender_context = f" for {user_profile['gender']}"

    if not query:
        query = f"latest fashion trends 2026 what to wear{gender_context}"
    else:
        # Expand user query into a concise but specific fashion search
        expansion_prompt = f"The user searched for fashion trends related to: '{query}'{gender_context}. Expand this into a highly specific search query for a search engine. Include requests for top models, celebrities, and specific current aesthetics related to this topic. CRITICAL: Focus exclusively on the year 2026. The returned query must be SHORT, maximum 6-8 words. Do not keyword stuff. Return ONLY the search query string, no quotes, no extra text."
        query = await chat_with_fastino("You are a search query optimizer for a fashion app. Reply only with the concise optimized query for the year 2026.", expansion_prompt)
        query = query.strip('"\'')

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": TAVILY_API_KEY,
                    "query": query,
                    "search_depth": "advanced",
                    "max_results": max_results,
                    "include_answer": True,
                    "include_images": True,
                },
            )
            data = response.json()
            raw_results = [
                {
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "content": r.get("content", ""),
                    "score": r.get("score", 0),
                }
                for r in data.get("results", [])
            ]
            
            # Deduplicate images so the LLM cannot repeat them
            raw_images = data.get("images", [])
            images_list = list(set(raw_images)) if raw_images else []
            
            prompt = f"""
Analyze these raw search results for fashion trends relating to: '{query}'. 
CURRENT YEAR: 2026. You must interpret all results as they relate to the fashion landscape in 2026.

You must return a JSON object with two keys:
1. "intro": A brief 1-2 sentence introduction to the trends.
2. "trends": A list of exactly 6 trend objects. Each object must have:
   - "title": A short catchy title for the trend.
   - "description": A concise description (max 2 sentences).
   - "image_url": A relevant image URL from the provided list. 

CRITICAL: Pick the MOST relevant images. DO NOT repeat images. If you run out of unique images, use null for "image_url".
CRITICAL: Return ONLY valid JSON. No markdown formatting around the JSON.

Available Images:
{images_list}

Search Data:
{raw_results}
"""
            
            llm_response = await chat_with_fastino("You are an expert fashion trend analyst who outputs only structured JSON.", prompt.strip())
            
            import json
            import re
            
            try:
                # Try to extract JSON if LLM added preamble
                json_match = re.search(r'\{.*\}', llm_response, re.DOTALL)
                if json_match:
                    parsed_data = json.loads(json_match.group())
                else:
                    parsed_data = json.loads(llm_response)
                
                intro = parsed_data.get("intro", "")
                trends = parsed_data.get("trends", [])
            except Exception as e:
                print(f"Error parsing LLM JSON: {e}")
                intro = "Here are the latest fashion trends synthesized for you."
                trends = [] # Fallback or parse from markdown if needed, but let's aim for JSON

            return {
                "success": True,
                "answer": intro, 
                "trends": trends,
                "results": raw_results,
                "images": data.get("images", []),
            }
    except Exception as e:
        return {"success": False, "error": str(e), "results": []}


async def search_deals(item_description: str, budget: float = None) -> dict:
    """Search for clothing deals matching a description."""
    query = f"best deals buy {item_description}"
    if budget:
        query += f" under ${budget}"
    query += " 2026 sale discount"

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": TAVILY_API_KEY,
                    "query": query,
                    "search_depth": "advanced",
                    "max_results": 5,
                    "include_answer": True,
                    "include_images": True,
                },
            )
            data = response.json()
            return {
                "success": True,
                "answer": data.get("answer", ""),
                "images": data.get("images", []),
                "deals": [
                    {
                        "title": r.get("title", ""),
                        "url": r.get("url", ""),
                        "content": r.get("content", ""),
                        "score": r.get("score", 0),
                    }
                    for r in data.get("results", [])
                ],
            }
    except Exception as e:
        return {"success": False, "error": str(e), "deals": []}


async def search_resale_price(item_description: str) -> dict:
    """Search for resale price points for an item to sell/donate."""
    query = f"resale price {item_description} used clothing value Poshmark eBay ThredUp"

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": TAVILY_API_KEY,
                    "query": query,
                    "search_depth": "basic",
                    "max_results": 5,
                    "include_answer": True,
                },
            )
            data = response.json()
            return {
                "success": True,
                "answer": data.get("answer", ""),
                "results": [
                    {
                        "title": r.get("title", ""),
                        "url": r.get("url", ""),
                        "content": r.get("content", ""),
                    }
                    for r in data.get("results", [])
                ],
            }
    except Exception as e:
        return {"success": False, "error": str(e), "results": []}


async def research_trends_yutori(topic: str = "fashion trends") -> dict:
    """Use Yutori Research API for deep fashion trend research."""
    if not YUTORI_API_KEY:
        return {"success": False, "error": "Yutori API key not configured"}

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            # Create a research task
            response = await client.post(
                "https://api.yutori.com/v1/research",
                headers={
                    "Authorization": f"Bearer {YUTORI_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "query": f"Latest {topic} in 2026. What are people wearing? What styles are trending?",
                },
            )

            if response.status_code == 200:
                data = response.json()
                return {"success": True, "research": data}
            else:
                return {"success": False, "error": f"Yutori API error: {response.status_code}"}

    except Exception as e:
        return {"success": False, "error": str(e)}
