"""Weather agent for outfit recommendations."""

import os
import httpx

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")


async def get_weather(city: str) -> dict:
    """Get current weather for a city. Uses wttr.in (no API key needed) with OpenWeather as fallback."""
    # Try wttr.in first (free, no key needed)
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.get(
                f"https://wttr.in/{city}?format=j1",
                headers={"User-Agent": "FitCheck/1.0"},
            )
            if response.status_code == 200:
                data = response.json()
                current = data.get("current_condition", [{}])[0]

                temp_f = int(current.get("temp_F", 70))
                temp_c = int(current.get("temp_C", 21))
                humidity = int(current.get("humidity", 50))
                description = current.get("weatherDesc", [{}])[0].get("value", "Clear")
                feels_like_f = int(current.get("FeelsLikeF", temp_f))
                wind_mph = int(current.get("windspeedMiles", 0))
                precip = float(current.get("precipMM", 0))

                # Determine clothing weather category
                if temp_f >= 85:
                    weather_category = "hot"
                elif temp_f >= 70:
                    weather_category = "warm"
                elif temp_f >= 55:
                    weather_category = "mild"
                elif temp_f >= 40:
                    weather_category = "cool"
                else:
                    weather_category = "cold"

                rain = precip > 0 or "rain" in description.lower() or "shower" in description.lower()

                return {
                    "success": True,
                    "city": city,
                    "temperature_f": temp_f,
                    "temperature_c": temp_c,
                    "feels_like_f": feels_like_f,
                    "humidity": humidity,
                    "description": description,
                    "wind_mph": wind_mph,
                    "rain": rain,
                    "weather_category": weather_category,
                    "summary": f"{city}: {temp_f}°F ({temp_c}°C), {description}. "
                               f"Feels like {feels_like_f}°F. "
                               f"{'Rainy - bring an umbrella!' if rain else ''} "
                               f"Category: {weather_category}",
                }
    except Exception:
        pass

    # Fallback: OpenWeather API
    if OPENWEATHER_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(
                    "https://api.openweathermap.org/data/2.5/weather",
                    params={
                        "q": city,
                        "appid": OPENWEATHER_API_KEY,
                        "units": "imperial",
                    },
                )
                if response.status_code == 200:
                    data = response.json()
                    temp_f = int(data["main"]["temp"])
                    description = data["weather"][0]["description"]

                    if temp_f >= 85:
                        weather_category = "hot"
                    elif temp_f >= 70:
                        weather_category = "warm"
                    elif temp_f >= 55:
                        weather_category = "mild"
                    elif temp_f >= 40:
                        weather_category = "cool"
                    else:
                        weather_category = "cold"

                    return {
                        "success": True,
                        "city": city,
                        "temperature_f": temp_f,
                        "description": description,
                        "weather_category": weather_category,
                        "rain": "rain" in description.lower(),
                        "summary": f"{city}: {temp_f}°F, {description}. Category: {weather_category}",
                    }
        except Exception:
            pass

    # Ultimate fallback
    return {
        "success": False,
        "city": city,
        "temperature_f": 70,
        "description": "Unable to fetch weather",
        "weather_category": "mild",
        "rain": False,
        "summary": f"Could not fetch weather for {city}. Assuming mild conditions.",
    }
