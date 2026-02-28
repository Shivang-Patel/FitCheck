"""Agent Orchestrator — the brain of FitCheck.

Coordinates all agents (vision, search, weather) to provide
intelligent outfit recommendations, trend analysis, and wardrobe management.
Uses Reka as the LLM reasoning engine.
"""

import os
import json
import re
from agents.search import search_fashion_trends, search_deals, search_resale_price
from agents.weather import get_weather
from agents.fastino import chat_with_fastino
from database import get_db, WardrobeItem
import urllib.parse

def build_system_prompt(profile: dict = None):
    base_prompt = """You are FitCheck AI, an expert personal fashion stylist and wardrobe manager. 
You help users:
1. Build and organize their wardrobe inventory
2. Get outfit recommendations based on weather, occasion, and personal style
3. Stay updated on fashion trends
4. Find deals on clothing they need
5. Identify items to sell or donate

You are enthusiastic, fashion-forward, and give practical advice. 
Always consider weather, occasion formality, and the user's existing wardrobe when making recommendations.
Be specific about which items to pair together and why they work."""

    if profile:
        profile_context = "\n\nUser Profile Context:"
        if profile.get("name") and profile["name"] != "User":
            profile_context += f"\n- Name: {profile['name']}"
        if profile.get("pronouns"):
            profile_context += f"\n- Pronouns: {profile['pronouns']}"
        if profile.get("gender"):
            profile_context += f"\n- Gender: {profile['gender']}"
        if profile.get("body_type"):
            profile_context += f"\n- Body Type: {profile['body_type']}"
        if profile.get("personal_style"):
            profile_context += f"\n- Personal Style Preferences: {profile['personal_style']}"
        if profile.get("sizes"):
            profile_context += f"\n- Clothing Sizes: {profile['sizes']}"
        if profile.get("budget"):
            profile_context += f"\n- Typical Budget: {profile['budget']}"
        
        if len(profile_context) > 25:
            base_prompt += profile_context
            
    return base_prompt


async def recommend_outfit(
    wardrobe_summary: str,
    city: str = "San Francisco",
    occasion: str = "casual day out",
    preferences: str = "",
    user_profile: dict = None,
) -> dict:
    """Generate outfit recommendations based on wardrobe, weather, and occasion."""

    # Step 1: Get weather
    weather_data = await get_weather(city)
    weather_summary = weather_data.get("summary", "Mild weather")
    weather_category = weather_data.get("weather_category", "mild")

    # Step 2: Search for current trend context
    trend_query = f"outfit ideas for {occasion} {weather_category} weather 2026"
    trends = await search_fashion_trends(trend_query, max_results=3)
    trend_context = trends.get("answer", "No trending data available")

    # Ensure wardrobe summary explicitly lists IDs clearly for the LLM
    wardrobe_list = "WARDROBE ITEMS (PLEASE USE THESE IDs):\n" + wardrobe_summary

    # Step 3: Build the prompt for the LLM
    prompt = f"""Based on the following context, recommend the best outfit:

**Weather:** {weather_summary}

**Occasion:** {occasion}

**User's Wardrobe:**
{wardrobe_list}

**Current Fashion Trends:**
{trend_context}

**User Preferences:** {preferences if preferences else "No specific preferences"}

Please recommend:
1. **Complete Outfit**: Specific items from the wardrobe to wear together. You MUST include the ID of each item you select in brackets, like this: `[ID: 5]` or `[ID: 12]`.
2. **Why This Works**: Explain why this combination is great for the weather and occasion
3. **Styling Tips**: Any accessories or styling suggestions
4. **What's Missing**: If the wardrobe lacks something important for this outfit, mention it

If the wardrobe is empty, suggest what items the user should buy first for a versatile wardrobe.

Format your response in a clear, readable way."""

    system_prompt = build_system_prompt(user_profile)
    recommendation = await chat_with_fastino(system_prompt, prompt)

    # Step 4: Generate outfit visualization image prompt
    image_prompt_query = f"""Create a concise 1-sentence image generation prompt to visualize a person wearing this exact outfit for {occasion} in {city}.
Outfit: {recommendation[:500]}
IMPORTANT: Only return the literal English prompt string for the image generator, nothing else. No quotes."""
    image_prompt = await chat_with_fastino(system_prompt, image_prompt_query)
    
    encoded_prompt = urllib.parse.quote(image_prompt.strip())
    image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=512&height=768&nologo=true"

    # Step 5: Extract IDs to send back the full images
    extracted_ids = []
    # Find all pattern instances of [ID: X]
    matches = re.finditer(r"\[ID:\s*(\d+)\]", recommendation, re.IGNORECASE)
    for match in matches:
        try:
            extracted_ids.append(int(match.group(1)))
        except ValueError:
            pass
            
    # Deduplicate
    extracted_ids = list(set(extracted_ids))
    
    selected_items = []
    if extracted_ids:
        db = next(get_db())
        items = db.query(WardrobeItem).filter(WardrobeItem.id.in_(extracted_ids)).all()
        selected_items = [item.to_dict() for item in items]
        
    return {
        "recommendation": recommendation,
        "image_url": image_url,
        "weather": weather_data,
        "trends_used": trend_context[:300] if trend_context else None,
        "selected_items": selected_items
    }


async def find_deals_for_wardrobe(
    wardrobe_summary: str,
    occasion: str = "",
    budget: float = None,
    user_profile: dict = None,
) -> dict:
    """Find deals on clothing items the user should buy."""

    # Ask LLM what the user needs with reasoning
    prompt = f"""Given this wardrobe, what clothing items is the user missing for a well-rounded wardrobe?
    
**Current Wardrobe:**
{wardrobe_summary}

**Upcoming Occasion:** {occasion if occasion else "General wardrobe improvement"}
**Budget:** {"$" + str(budget) if budget else "No specific budget"}

You must return a JSON list of the top 3 items they should buy. Each object must have:
1. "item": The name of the item (e.g. "navy blue blazer").
2. "reasoning": A 1-sentence explanation of why they need this (e.g. "Perfect for formal office meetings and pairs well with your existing grey trousers.").

Return ONLY valid JSON.
"""

    system_prompt = build_system_prompt(user_profile)
    llm_output = await chat_with_fastino(system_prompt, prompt)
    
    import json
    import re
    
    try:
        json_match = re.search(r'\[.*\]', llm_output, re.DOTALL)
        if json_match:
            needed_items = json.loads(json_match.group())
        else:
            needed_items = json.loads(llm_output)
    except:
        # Fallback to simple parsing if JSON fails
        needed_items = []
        lines = llm_output.strip().split("\n")
        for line in lines[:3]:
            clean = line.strip().lstrip("0123456789.-) ").strip()
            if clean:
                needed_items.append({"item": clean, "reasoning": "This item would complete your wardrobe."})

    # Search for deals on each suggested item
    final_deals = []
    for item_data in needed_items:
        item_name = item_data.get("item")
        deals_resp = await search_deals(item_name, budget)
        
        # Distribute images to each deal
        images = deals_resp.get("images", [])
        deals_list = []
        for idx, deal in enumerate(deals_resp.get("deals", [])[:3]):
            # Assign a unique image to each deal if available
            deal_image = images[idx] if idx < len(images) else (images[0] if images else None)
            deal["image_url"] = deal_image
            deals_list.append(deal)
            
        final_deals.append({
            "item": item_name,
            "reasoning": item_data.get("reasoning"),
            "deals": deals_list
        })

    return {
        "success": True,
        "recommendations": final_deals
    }


async def analyze_declutter(items: list[dict], user_profile: dict = None) -> dict:
    """Identify items to sell/donate and suggest price points for EVERY item using batching."""
    if not items:
        return {"success": False, "analysis": "Your wardrobe is empty!"}

    system_prompt = build_system_prompt(user_profile)
    all_results = []
    
    # Process in batches of 15 to avoid token limits and improve JSON reliability
    batch_size = 15
    for i in range(0, len(items), batch_size):
        batch = items[i : i + batch_size]
        
        wardrobe_list = "\n".join([
            f"[ID: {item['id']}] {item['color']} {item['category']} ({item.get('subcategory', '')}) | Style: {item['style']} | Condition: {item['condition']}"
            for item in batch
        ])

        prompt = f"""You are a professional wardrobe auditor. Analyze these {len(batch)} items and provide a verdict (Keep or Sell).
        
**Items to Audit:**
{wardrobe_list}

**Output Requirements:**
You MUST return a JSON list of objects, one for each item ID provided. Each object must have:
1. "item_id": The exact integer ID.
2. "analysis": A concise 1-sentence audit.
3. "verdict": Exactly "Keep" or "Sell".
4. "estimated_price": A realistic resale price (number) or null.
5. "reasoning": Why you gave this verdict.

Return ONLY the raw JSON array.
"""
        try:
            llm_output = await chat_with_fastino(system_prompt, prompt)
            # Extract JSON from potential markdown fluff
            json_match = re.search(r'\[.*\]', llm_output, re.DOTALL)
            if json_match:
                batch_analyses = json.loads(json_match.group())
            else:
                batch_analyses = json.loads(llm_output)
            
            # Map analyses back to items to include image_url
            item_map = {item['id']: item for item in batch}
            for analysis in batch_analyses:
                item_id = analysis.get("item_id")
                if item_id in item_map:
                    all_results.append({
                        **analysis,
                        "item_details": item_map[item_id]
                    })
        except Exception as e:
            print(f"Error in batch {i//batch_size}: {e}")
            continue # Try next batch if one fails

    if not all_results:
        return {"success": False, "error": "Failed to generate audit. Please try again."}

    return {
        "success": True,
        "results": all_results
    }


async def chat(
    user_message: str,
    wardrobe_summary: str = "",
    city: str = "",
    user_profile: dict = None,
) -> str:
    """General chat with the FitCheck agent."""

    context = build_system_prompt(user_profile)
    if wardrobe_summary:
        context += f"\n\nUser's current wardrobe:\n{wardrobe_summary}"
    if city:
        weather = await get_weather(city)
        context += f"\n\nCurrent weather: {weather.get('summary', '')}"

    return await chat_with_fastino(context, user_message)
