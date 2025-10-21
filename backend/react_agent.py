# backend/react_agent.py
import os
import re
import requests
from typing import Dict, Any, List, Tuple, Optional

from dotenv import load_dotenv
from openai import OpenAI
from .prompts import REACT_SYSTEM_PROMPT

# Ensure environment variables from .env are available before using them
load_dotenv()

OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
# Instantiate OpenAI client (reads key from env or explicit arg)
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# ---- Simple memory for the last known user location (from frontend) ----
# In production, persist per-session/user. For demo: keep in memory.
_last_location: Dict[str, Any] = {
    "city": None,
    "region": None,
    "country": None,
    "lat": None,
    "lon": None,
}

# ---------- Tools ----------

def get_location() -> Dict[str, Any]:
    '''Return latest known location the browser provided.'''
    if _last_location.get("lat") is None:
        return {"error": "Location not set. Please share your location first by clicking the 'Share my location' button."}
    return {
        "city": _last_location.get("city", "Unknown"),
        "region": _last_location.get("region"),
        "country": _last_location.get("country"),
        "lat": _last_location["lat"],
        "lon": _last_location["lon"]
    }

def _reverse_geocode(lat: float, lon: float) -> Dict[str, Any]:
    '''Reverse geocode (lat, lon) to nearest place using BigDataCloud (free, no key required).'''
    try:
        # Use BigDataCloud's free reverse geocoding API
        resp = requests.get(
            "https://api.bigdatacloud.net/data/reverse-geocode-client",
            params={
                "latitude": lat,
                "longitude": lon,
                "localityLanguage": "en"
            },
            timeout=10,
        )
        
        if resp.status_code == 200:
            data = resp.json()
            city = data.get("city") or data.get("locality") or data.get("principalSubdivision")
            region = data.get("principalSubdivision")
            country = data.get("countryName")
            
            if city:
                return {
                    "city": city,
                    "region": region,
                    "country": country,
                    "lat": lat,
                    "lon": lon,
                }
    except Exception as e:
        print(f"BigDataCloud reverse geocoding failed: {e}, trying fallback...")
    
    # Fallback: try Nominatim (OpenStreetMap)
    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/reverse",
            params={
                "lat": lat,
                "lon": lon,
                "format": "json",
                "addressdetails": 1,
            },
            headers={"User-Agent": "ReActWeatherAgent/1.0"},
            timeout=10,
        )
        
        if resp.status_code == 200:
            data = resp.json()
            address = data.get("address", {})
            city = (address.get("city") or address.get("town") or 
                   address.get("village") or address.get("municipality"))
            region = address.get("state") or address.get("region")
            country = address.get("country")
            
            if city:
                return {
                    "city": city,
                    "region": region,
                    "country": country,
                    "lat": lat,
                    "lon": lon,
                }
    except Exception as e:
        print(f"Nominatim reverse geocoding failed: {e}")
    
    # Last resort: return coordinates as string
    return {
        "city": f"Location ({lat:.4f}, {lon:.4f})",
        "region": None,
        "country": None,
        "lat": lat,
        "lon": lon
    }

def _city_to_coords(city: str) -> Optional[Tuple[float, float]]:
    resp = requests.get(
        "https://geocoding-api.open-meteo.com/v1/search",
        params={"name": city, "count": 1, "language": "en"},
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()
    if data.get("results"):
        r = data["results"][0]
        return float(r["latitude"]), float(r["longitude"])
    return None

def get_current_weather(arg: str) -> Dict[str, Any]:
    '''Accepts "city" or "lat,lon". Returns current weather via Open-Meteo.'''
    lat, lon = None, None
    arg = (arg or "").strip()

    if "," in arg:
        try:
            lat_s, lon_s = arg.split(",", 1)
            lat, lon = float(lat_s), float(lon_s)
        except Exception:
            pass
    else:
        # treat as city name
        coords = _city_to_coords(arg) if arg else None
        if coords:
            lat, lon = coords

    # fallback to last known location if nothing given/resolved
    if lat is None or lon is None:
        if _last_location.get("lat") is not None:
            lat, lon = _last_location["lat"], _last_location["lon"]
        else:
            return {"error": "No coordinates available. Provide a city or set location first."}

    # Current weather
    try:
        resp = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "current": ["temperature_2m", "relative_humidity_2m", "apparent_temperature",
                            "precipitation", "weather_code", "wind_speed_10m"],
            },
            timeout=10,
        )
        resp.raise_for_status()
        w = resp.json().get("current", {})
        place = _reverse_geocode(lat, lon)
        
        # Simplify the weather response for better readability
        return {
            "location": f"{place.get('city', 'Unknown')}, {place.get('region', '')}".strip(', '),
            "temperature": f"{w.get('temperature_2m', 'N/A')}°C",
            "feels_like": f"{w.get('apparent_temperature', 'N/A')}°C",
            "humidity": f"{w.get('relative_humidity_2m', 'N/A')}%",
            "wind_speed": f"{w.get('wind_speed_10m', 'N/A')} km/h",
            "precipitation": f"{w.get('precipitation', 0)} mm",
            "weather_code": w.get('weather_code', 'N/A'),
            "coordinates": {"lat": lat, "lon": lon}
        }
    except Exception as e:
        return {"error": f"Failed to fetch weather: {str(e)}"}

# ---------- ReAct Loop ----------

ACTION_PAT = re.compile(r"^Action:\s*(\w+):\s*(.*)$", re.IGNORECASE | re.MULTILINE)
ANSWER_PAT = re.compile(r"^Answer:\s*(.*)$", re.IGNORECASE | re.DOTALL)

def run_react_loop(question: str, max_loops: int = 8) -> Dict[str, Any]:
    '''Run the ReAct loop until an Answer is produced or loops are exhausted.'''
    print(f"\n{'='*60}")
    print(f"NEW QUESTION: {question}")
    print(f"{'='*60}")
    
    messages: List[Dict[str, str]] = [
        {"role": "system", "content": REACT_SYSTEM_PROMPT},
        {"role": "user", "content": f"Question: {question}"},
    ]

    for i in range(max_loops):
        print(f"\n--- Iteration #{i + 1} ---")
        resp = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            temperature=0.2,
        )
        content = resp.choices[0].message.content.strip()
        print(content)

        # Did we get an Answer?
        m_ans = ANSWER_PAT.search(content)
        if m_ans:
            print("\nAgent finished with task")
            return {"answer": m_ans.group(1).strip(), "trace": messages + [{"role": "assistant", "content": content}]}

        # Did we get an Action?
        m_act = ACTION_PAT.search(content)
        if m_act:
            tool = m_act.group(1)
            arg = m_act.group(2).strip()
            observation: Dict[str, Any]

            if tool.lower() == "getlocation":
                print(f"Calling function {tool} with argument {arg}")
                observation = get_location()
                print(f"Observation result: {observation}")
            elif tool.lower() == "getcurrentweather":
                print(f"Calling function {tool} with argument {arg}")
                observation = get_current_weather(arg)
                print(f"Observation result: {observation}")
            else:
                observation = {"error": f"Unknown tool: {tool}"}

            # Append the assistant turn and the tool observation, then continue
            messages.append({"role": "assistant", "content": content})
            messages.append({"role": "user", "content": f"Observation: {observation}"})
            continue

        # Neither Answer nor Action → Model is confused or question is out of scope
        # Give it one chance to clarify, then force an answer
        if i == 0:
            messages.append({"role": "assistant", "content": content})
            messages.append({"role": "user", "content": "Observation: This question may not require location or weather tools. If you can answer directly, please provide your Answer now."})
        else:
            # Model keeps failing to give answer - return error with helpful message
            return {
                "answer": "I'm a specialized agent focused on questions about your location and weather. Your question doesn't seem to require those tools. If you have questions about where you are or what the weather is like, I'm happy to help!",
                "trace": messages + [{"role": "assistant", "content": content}]
            }
    
    return {"error": "Max loops reached without final Answer.", "trace": messages}
