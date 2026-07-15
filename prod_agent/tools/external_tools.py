import requests
import json
import urllib.parse
import webbrowser
import calendar
import datetime
from typing import List, Optional
from prod_agent.config.settings import API_NINJAS_KEY, OPENTRIPMAP_API_KEY
from prod_agent.tools.decorators import time_tool

@time_tool
def get_coordinates(location: str) -> dict:
    print(f"   [Tool Called] Nominatim API: Fetching coordinates for '{location}'...")
    url = f"https://nominatim.openstreetmap.org/search?q={urllib.parse.quote(location)}&format=json"
    headers = {'User-Agent': 'AgenticWorkflow/1.0'}
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()
        if data:
            coords = {"lat": float(data[0]["lat"]), "lon": float(data[0]["lon"])}
            print(f"   [Tool Success] Found coordinates: {coords}")
            return coords
    except (requests.exceptions.RequestException, IndexError, json.JSONDecodeError) as e:
        print(f"   [Tool Error] API request failed for {location}: {e}")
    return None

@time_tool
def get_route_data(coords1: dict, coords2: dict) -> dict:
    print(f"   [Tool Called] OSRM API: Calculating route between {coords1} and {coords2}...")
    coords_str = f"{coords1['lon']},{coords1['lat']};{coords2['lon']},{coords2['lat']}"
    url = f"http://router.project-osrm.org/route/v1/driving/{coords_str}?overview=false"
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        if data.get('code') == 'Ok':
            route_info = data['routes'][0]
            result = {"distance": route_info['distance'] / 1000, "duration": route_info['duration'] / 60}
            print(f"   [Tool Success] Route segment calculated: {result['distance']:.2f} km, {result['duration']:.0f} min.")
            return result
    except (requests.exceptions.RequestException, json.JSONDecodeError, KeyError) as e:
        print(f"   [Tool Error] OSRM API request failed: {e}")
    return None

@time_tool
def play_song_on_youtube(song_name: str, movie_name: str) -> str:
    print(f"   [Tool Called] YouTube: Searching for '{song_name}' from '{movie_name}'...")
    query = f"{song_name} {movie_name} official song"
    url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}"
    try:
        webbrowser.open(url)
        return f"✅ Opening YouTube to play '{song_name}' from the movie '{movie_name}'."
    except Exception as e:
        return f"Could not open web browser: {e}"

@time_tool
def search_google_scholar(topic: str) -> str:
    print(f"   [Tool Called] Google Scholar: Searching for papers on '{topic}'...")
    url = f"https://scholar.google.com/scholar?q={urllib.parse.quote(topic)}"
    try:
        webbrowser.open(url)
        return f"✅ Opening Google Scholar to search for papers on '{topic}'."
    except Exception as e:
        return f"Could not open web browser: {e}"

@time_tool
def get_exercise_examples(exercise_type: str) -> List[dict]:
    print(f"   [Tool Called] Exercises API: Fetching '{exercise_type}' exercises...")
    if not API_NINJAS_KEY: return []
    url = f"https://api.api-ninjas.com/v1/exercises?type={exercise_type}"
    headers = {'X-Api-Key': API_NINJAS_KEY}
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        return response.json()[:3]
    except requests.exceptions.RequestException as e:
        print(f"   [Tool Error] Could not fetch exercises: {e}")
        return []

@time_tool
def get_points_of_interest(location_coords: dict, interests: List[str]) -> Optional[List[str]]:
    if not OPENTRIPMAP_API_KEY: return ["Visit the city center (API key not configured)"]
    print(f"   [Tool Called] OpenTripMap API: Finding POIs for interests: {interests}...")
    interest_mapping = {"history": "historic_architecture,fortifications", "food": "foods,restaurants", "art": "art_galleries", "nature": "nature_reserves,gardens_and_parks", "beaches": "beaches", "shopping": "malls"}
    kinds = ",".join(list(set([interest_mapping.get(i.lower(), "") for i in interests])))
    if not kinds: return None
    url = (f"https://api.opentripmap.com/0.1/en/places/radius?radius=20000&lon={location_coords['lon']}&lat={location_coords['lat']}"
           f"&kinds={kinds}&limit=5&format=json&apikey={OPENTRIPMAP_API_KEY}")
    try:
        response = requests.get(url)
        response.raise_for_status()
        return list(set([place['name'] for place in response.json() if place.get('name')]))
    except requests.RequestException as e:
        print(f"   [Tool Error] OpenTripMap API failed: {e}")
    return None

@time_tool
def get_historical_weather(location_coords: dict, month_name: str) -> Optional[str]:
    print(f"   [Tool Called] Open-Meteo API: Getting historical weather for {month_name}...")
    try:
        month_number = list(calendar.month_name).index(month_name.title())
        year = datetime.datetime.now().year - 1
        _, last_day = calendar.monthrange(year, month_number)
        start_date, end_date = f"{year}-{month_number:02d}-01", f"{year}-{month_number:02d}-{last_day:02d}"
        url = (f"https://archive-api.open-meteo.com/v1/archive?latitude={location_coords['lat']}&longitude={location_coords['lon']}"
               f"&start_date={start_date}&end_date={end_date}&daily=temperature_2m_mean")
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        if 'daily' in data and 'temperature_2m_mean' in data['daily']:
            temps = [t for t in data['daily']['temperature_2m_mean'] if t is not None]
            if not temps: return "Historical weather data not available."
            avg_temp = sum(temps) / len(temps)
            return f"Historically, {month_name.title()} has an average temperature around **{avg_temp:.1f}°C**."
    except Exception as e:
        print(f"   [Tool Error] Open-Meteo API failed: {e}")
    return "Weather data unavailable."
