"""Reka Vision agent for clothing image analysis."""

import os
import json
import httpx

REKA_API_KEY = os.getenv("REKA_API_KEY", "")


CLOTHING_ANALYSIS_PROMPT = """You are an expert fashion analyst with a keen eye for detail. Analyze this clothing item image and extract the following metadata in JSON format.
BE HIGHLY SPECIFIC. Do NOT just default to "casual" or "all-season" unless it is genuinely a generic item. Look closely at the cut, material, design, and silhouette to determine its true style and season.

{
  "category": "one of: shirt, t-shirt, blouse, sweater, hoodie, jacket, coat, blazer, vest, pants, jeans, shorts, skirt, dress, suit, shoes, sneakers, boots, sandals, hat, scarf, belt, bag, watch, jewelry, tie, other",
  "subcategory": "more specific type within the category (e.g., 'maxi dress', 'halter top', 'cowl neck blouse', 'chinos')",
  "color": "primary color(s), e.g. 'navy blue', 'black and white striped', 'ivory'",
  "pattern": "one of: solid, striped, plaid, checkered, floral, geometric, abstract, animal-print, polka-dot, paisley, camo, other",
  "style": "one of: casual, streetwear, athletic, business-casual, business, formal, bohemian, preppy, vintage, minimalist, avant-garde, night-out, elegant, other (CHOOSE THE MOST ACCURATE)",
  "season": "one of: spring, summer, fall, winter, all-season (Do not just say 'all-season' for everything; be specific to the material/cut)",
  "formality": "one of: casual, smart-casual, business-casual, business, formal, black-tie, night-out",
  "material": "best guess of material based on texture/drape, e.g. 'cotton', 'denim', 'leather', 'polyester', 'wool', 'silk', 'linen', 'satin'",
  "brand": "brand name if visible, otherwise null",
  "condition": "one of: new, good, worn, old — based on visual appearance",
  "estimated_value": "estimated resale value in USD as a number",
  "description": "a brief 1-sentence description of the item highlighting its key features"
}

Return ONLY valid JSON, no markdown formatting, no extra text."""


OUTFIT_VISUALIZATION_PROMPT = """You are a fashion stylist. Given the following outfit combination, describe in vivid detail how a person would look wearing this outfit. Be specific about how the pieces work together, the overall vibe, and any styling tips.

Outfit items:
{items}

Weather: {weather}
Occasion: {occasion}

Provide a detailed visual description that helps the person imagine themselves in this outfit."""

BODY_TYPE_ANALYSIS_PROMPT = """You are an expert fashion stylist. Look at these photos of a person.
Based on the visual evidence across all the provided photos, estimate their general body type and typical clothing sizes.
Choose the MOST appropriate descriptor for body type from this list (or a combination of two):
Athletic, Curvy, Petite, Tall, Slim, Average, Broad-Shouldered, Muscular.

Also estimate their typical clothing sizes (e.g., Tops: M, Pants: 32, Shoes: 10 or Tops: S, Pants: 4).

Respond ONLY with a valid JSON document in this exact format, with no markdown formatting or extra text:
{
  "body_type": "The estimated body type",
  "sizes": "The estimated clothing sizes string"
}"""


async def analyze_clothing_image(image_base64: str, mime_type: str = "image/jpeg") -> dict:
    """Analyze a clothing image and extract metadata using Reka Flash over HTTP."""
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                "https://api.reka.ai/v1/chat",
                headers={
                    "Content-Type": "application/json",
                    "X-Api-Key": REKA_API_KEY,
                },
                json={
                    "model": "reka-flash",
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "image_url",
                                    "image_url": f"data:{mime_type};base64,{image_base64}",
                                },
                                {"type": "text", "text": CLOTHING_ANALYSIS_PROMPT},
                            ],
                        }
                    ],
                },
            )

            if response.status_code != 200:
                raise Exception(f"Reka API error: {response.status_code} - {response.text}")

            data = response.json()
            response_text = data.get("responses", [{}])[0].get("message", {}).get("content", "{}")
            
            # Clean up response - strip markdown code blocks if present
            response_text = response_text.strip()
            if response_text.startswith("```"):
                response_text = response_text.split("\n", 1)[1]
            if response_text.endswith("```"):
                response_text = response_text.rsplit("```", 1)[0]
            response_text = response_text.strip()

            metadata = json.loads(response_text)
            return {"success": True, "metadata": metadata}

    except Exception as e:
        return {"success": False, "error": str(e), "metadata": {
            "category": "unknown",
            "color": "unknown",
            "style": "casual",
            "season": "all-season",
            "formality": "casual",
            "condition": "good",
            "description": "Unable to analyze image",
        }}


async def describe_outfit(items_description: str, weather: str, occasion: str) -> str:
    """Generate a vivid description of an outfit combination using Reka over HTTP."""
    try:
        prompt = OUTFIT_VISUALIZATION_PROMPT.format(
            items=items_description,
            weather=weather,
            occasion=occasion,
        )

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                "https://api.reka.ai/v1/chat",
                headers={
                    "Content-Type": "application/json",
                    "X-Api-Key": REKA_API_KEY,
                },
                json={
                    "model": "reka-flash",
                    "messages": [
                        {"role": "user", "content": [{"type": "text", "text": prompt}]},
                    ],
                },
            )

            if response.status_code == 200:
                data = response.json()
                return data.get("responses", [{}])[0].get("message", {}).get("content", "")
            else:
                return f"Unable to generate outfit visualization: API error {response.status_code}"

    except Exception as e:
        return f"Unable to generate outfit visualization: {str(e)}"

async def analyze_body_type(images: list[tuple[str, str]]) -> dict:
    """Analyze multiple images of a user to determine their body type and sizes using Reka Flash over HTTP."""
    if not images:
        return {}
        
    try:
        content_items = []
        # Add all images to the request
        for image_base64, mime_type in images:
            content_items.append({
                "type": "image_url",
                "image_url": f"data:{mime_type};base64,{image_base64}",
            })
            
        # Add the text prompt at the end
        content_items.append({
            "type": "text",
            "text": BODY_TYPE_ANALYSIS_PROMPT
        })

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                "https://api.reka.ai/v1/chat",
                headers={
                    "Content-Type": "application/json",
                    "X-Api-Key": REKA_API_KEY,
                },
                json={
                    "model": "reka-flash",
                    "messages": [
                        {
                            "role": "user",
                            "content": content_items,
                        }
                    ],
                },
            )

            if response.status_code == 200:
                data = response.json()
                result = data.get("responses", [{}])[0].get("message", {}).get("content", "{}")
                
                # Clean up response 
                result = result.strip()
                if result.startswith("```"):
                    try:
                        result = result.split("\n", 1)[1]
                    except Exception:
                        pass
                if result.endswith("```"):
                    result = result.rsplit("```", 1)[0]
                result = result.strip()
                
                try:
                    return json.loads(result)
                except Exception as e:
                    print(f"Failed to parse JSON body type response: {result}")
                    return {"body_type": result[:50] + "..." if len(result) > 50 else result}
            else:
                print(f"Reka API error body type: {response.text}")
                return {}

    except Exception as e:
        print(f"Error analyzing body type: {str(e)}")
        return {}
