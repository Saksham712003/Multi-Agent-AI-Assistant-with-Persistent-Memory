import requests
import json
from typing import TypedDict, List, Optional
from langgraph.graph import StateGraph, END
import time
import webbrowser
import urllib.parse
import re
import os
import calendar
import datetime
from functools import wraps


API_NINJAS_KEY = os.getenv("API_NINJAS_KEY", "1U21bbOr9IUh6iKcmGAt4w==lMhu3aL1Z9MRxyRm")
OPENTRIPMAP_API_KEY = os.getenv("OPENTRIPMAP_API_KEY", "5ae2e3f221c38a28845f05b6357568102e6fbcd34e7c503b7da45361")


YOUR_BASE_URL = "http://10.10.21.6:8002/v1/chat/completions"
YOUR_MODEL_NAME = "unsloth/qwen3-4b-unsloth-bnb-4bit"


def get_gpu_memory_info():
    """Get GPU memory info from the remote Flask server on the VM."""
    
    remote_api_url = "http://10.10.21.6:5000/gpu-metrics" 
    
    try:
        response = requests.get(remote_api_url, timeout=5)
        response.raise_for_status() 
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"  Could not connect to remote GPU monitoring API: {e}")
        return "GPU monitoring not available"

def time_agent(agent_func):
    """Decorator that measures the execution time of an entire agent node."""
    @wraps(agent_func)
    def wrapper(state: "AgentState") -> "AgentState":
        agent_name = agent_func.__name__
        
        gpu_before = get_gpu_memory_info()
        if isinstance(gpu_before, list) and gpu_before:
            print(f"   [GPU Memory] Before '{agent_name}': {gpu_before[0]['used_memory_mb']:.1f}MB used")
        
        start_time = time.time()
        result_state = agent_func(state)
        end_time = time.time()
        duration = end_time - start_time
        
        gpu_after = get_gpu_memory_info()
        if isinstance(gpu_after, list) and gpu_after:
            print(f"   [GPU Memory] After '{agent_name}': {gpu_after[0]['used_memory_mb']:.1f}MB used")
            if isinstance(gpu_before, list) and gpu_before:
                memory_diff = gpu_after[0]['used_memory_mb'] - gpu_before[0]['used_memory_mb']
                print(f"   [GPU Memory] Change: {memory_diff:+.1f}MB")
        
        print(f"   [Latency Monitor] '{agent_name}' took {duration:.2f} seconds.")
        return result_state
    return wrapper

def time_tool(tool_func):
    """Decorator that measures the execution time of a single tool or API call."""
    @wraps(tool_func)
    def wrapper(*args, **kwargs):
        tool_name = tool_func.__name__
        start_time = time.time()
        result = tool_func(*args, **kwargs)
        end_time = time.time()
        duration = end_time - start_time
        print(f"   [API Latency] '{tool_name}' call took {duration:.2f}s")
        return result
    return wrapper

@time_tool
def get_coordinates(location: str) -> dict:
    """Calls the OpenStreetMap Nominatim API to get coordinates for a location."""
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
    """Calls OSRM API and returns route details as a dictionary."""
    print(f"   [Tool Called] OSRM API: Calculating route between {coords1} and {coords2}...")
    coords_str = f"{coords1['lon']},{coords1['lat']};{coords2['lon']},{coords2['lat']}"
    url = f"http://router.project-osrm.org/route/v1/driving/{coords_str}?overview=false"
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        if data.get('code') == 'Ok':
            route_info = data['routes'][0]
            distance_km = route_info['distance'] / 1000
            duration_min = route_info['duration'] / 60
            result = {"distance": distance_km, "duration": duration_min}
            print(f"   [Tool Success] Route segment calculated: {result['distance']:.2f} km, {result['duration']:.0f} min.")
            return result
    except (requests.exceptions.RequestException, json.JSONDecodeError, KeyError) as e:
        print(f"   [Tool Error] OSRM API request failed: {e}")
    return None

@time_tool
def play_song_on_youtube(song_name: str, movie_name: str) -> str:
    """Opens a YouTube search."""
    print(f"   [Tool Called] YouTube: Searching for '{song_name}' from '{movie_name}'...")
    query = f"{song_name} {movie_name} official song"
    url = f"https://www.youtube.com/results?search_query={urllib.parse.quote(query)}"
    try:
        webbrowser.open(url)
        return f" Opening YouTube to play '{song_name}' from the movie '{movie_name}'."
    except Exception as e:
        return f"Could not open web browser: {e}"

@time_tool
def search_google_scholar(topic: str) -> str:
    """Opens Google Scholar search."""
    print(f"   [Tool Called] Google Scholar: Searching for papers on '{topic}'...")
    url = f"https://scholar.google.com/scholar?q={urllib.parse.quote(topic)}"
    try:
        webbrowser.open(url)
        return f" Opening Google Scholar to search for papers on '{topic}'."
    except Exception as e:
        return f"Could not open web browser: {e}"

@time_tool
def get_exercise_examples(exercise_type: str) -> List[dict]:
    """Calls API-Ninjas Exercises API."""
    print(f"   [Tool Called] Exercises API: Fetching '{exercise_type}' exercises...")
    if not API_NINJAS_KEY:
        print("   [Tool Error] API-Ninjas key not configured.")
        return []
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
    """Finds points of interest (POIs) using the OpenTripMap API."""
    if not OPENTRIPMAP_API_KEY or "YOUR_OPENTRIPMAP_API_KEY" in OPENTRIPMAP_API_KEY:
        print("   [Tool Warning] OpenTripMap API key not configured.")
        return ["Visit the city center (API key not configured)"]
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
    """Gets historical weather for a location in a given month using Open-Meteo."""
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


@time_tool
def call_llm(system_prompt: str, user_prompt: str, is_json: bool = False) -> str or dict: # type: ignore
    """Generic LLM call function."""
    print("   [LLM Called] Processing request...")
    
    gpu_before = get_gpu_memory_info()
    if isinstance(gpu_before, list) and gpu_before:
        print(f"   [GPU Memory] Before LLM call: {gpu_before[0]['used_memory_mb']:.1f}MB used")
    
    payload = {"model": YOUR_MODEL_NAME, "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}], "temperature": 0.2 if is_json else 0.7}
    if is_json: payload["response_format"] = {"type": "json_object"}
    headers = {"Content-Type": "application/json"}
    try:
        response = requests.post(YOUR_BASE_URL, json=payload, headers=headers, timeout=90)
        response.raise_for_status()
        content = response.json()['choices'][0]['message']['content']
        
        gpu_after = get_gpu_memory_info()
        if isinstance(gpu_after, list) and gpu_after:
            print(f"   [GPU Memory] After LLM call: {gpu_after[0]['used_memory_mb']:.1f}MB used")
            if isinstance(gpu_before, list) and gpu_before:
                memory_diff = gpu_after[0]['used_memory_mb'] - gpu_before[0]['used_memory_mb']
                print(f"   [GPU Memory] LLM memory change: {memory_diff:+.1f}MB")
        
        if is_json:
            content = re.sub(r'```json\n|\n```', '', content).strip()
            return json.loads(content)
        return content
    except (requests.exceptions.RequestException, json.JSONDecodeError, KeyError) as e:
        print(f"   [LLM Error] LLM call failed: {e}")
        return {"intent_type": "error", "details": {"reason": "LLM call failed."}} if is_json else "Sorry, I could not process the request."


class AgentState(TypedDict):
    intent: str
    intent_type: str
    locations: List[str]
    song_name: str
    movie_name: str
    topic: str
    height: int
    weight: int
    age: int
    gender: str
    destination: str
    duration_days: Optional[int]
    interests: Optional[List[str]]
    month: str
    result: str

@time_agent
def orchestrator_agent(state: AgentState) -> AgentState:
    """Entry point agent. Classifies intent and extracts entities."""
    print("\n--- 1. Executing Orchestrator Agent ---")
    current_date_str = datetime.datetime.now().strftime("%Y-%m-%d")
    system_prompt = f"""You are an intelligent dispatcher. Analyze the user's request, classify their intent, and extract information into a valid JSON object. The current date is {current_date_str}.

- intent 'route': requires 'locations' (at least two).
- intent 'song': requires 'song_name' and 'movie_name'.
- intent 'research': requires a 'topic'.
- intent 'wellness_plan': requires 'height' (cm), 'weight' (kg), 'age', and 'gender'.
- intent 'holiday_plan': requires 'destination', 'duration_days', 'interests', and 'month'. Resolve relative months like "next month". If duration or interests are not specified, their value should be null.
- intent 'error': if unclear.

Respond with a single JSON object: {{"intent_type": "...", "details": {{...}}}}.

Example route: {{"intent_type": "route", "details": {{"locations": ["Delhi", "Agra", "Jaipur"]}}}}
Example song: {{"intent_type": "song", "details": {{"song_name": "Chaiyya Chaiyya", "movie_name": "Dil Se"}}}}
Example research: {{"intent_type": "research", "details": {{"topic": "Quantum Computing"}}}}
Example wellness: {{"intent_type": "wellness_plan", "details": {{"height": 175, "weight": 85, "age": 30, "gender": "male"}}}}
Example holiday: {{"intent_type": "holiday_plan", "details": {{"destination": "Goa", 'duration_days': 5, 'interests': ['beaches', 'food'], 'month': 'December'}}}}
Example vague holiday: {{"intent_type": "holiday_plan", "details": {{"destination": "Shimla", "duration_days": null, "interests": null, "month": "October"}}}}"""
    
    llm_response = call_llm(system_prompt, state['intent'], is_json=True)
    state['intent_type'] = llm_response.get("intent_type", "error")
    state.update(llm_response.get("details", {}))
    print(f"   [Orchestrator] Intent classified as '{state['intent_type']}'.")
    return state

@time_agent
def path_agent(state: AgentState) -> AgentState:
    """Calculates a multi-leg journey."""
    print("\n--- 2a. Executing Path Agent ---")
    locations = state['locations']
    if not locations or len(locations) < 2:
        state['result'] = "I need at least two locations to calculate a route."
        return state
    all_coords = [get_coordinates(loc) for loc in locations]
    if not all(all_coords):
        state['result'] = "Failed to find coordinates for one or more locations."
        return state
    total_distance, total_duration = 0, 0
    for i in range(len(all_coords) - 1):
        print(f"--- Calculating segment {i+1}: {locations[i]} -> {locations[i+1]} ---")
        segment_data = get_route_data(all_coords[i], all_coords[i+1])
        if segment_data:
            total_distance += segment_data["distance"]
            total_duration += segment_data["duration"]
        else:
            state['result'] = f"Could not calculate the route from {locations[i]} to {locations[i+1]}."
            return state
    hours, minutes = int(total_duration // 60), int(total_duration % 60)
    state['result'] = (f" The total driving distance for your trip from {locations[0]} to {locations[-1]} "
                       f"is approximately **{total_distance:.2f} km**. \nEstimated total travel time is **{hours} hours and {minutes} minutes**.")
    return state

@time_agent
def song_agent(state: AgentState) -> AgentState:
    """Plays a song on YouTube."""
    print("\n--- 2b. Executing Song Agent ---")
    state['result'] = play_song_on_youtube(state['song_name'], state['movie_name'])
    return state

@time_agent
def research_agent(state: AgentState) -> AgentState:
    """Searches Google Scholar."""
    print("\n--- 2c. Executing Research Agent ---")
    state['result'] = search_google_scholar(state['topic'])
    return state

@time_agent
def wellness_agent(state: AgentState) -> AgentState:
    """Creates a personalized diet and exercise plan."""
    print("\n--- 2d. Executing Wellness Agent ---")
    try:
        height, weight, age, gender = state['height'], state['weight'], state['age'], state['gender']
    except KeyError:
        state['result'] = "Missing personal details for wellness plan."
        return state
    height_m = height / 100
    bmi = round(weight / (height_m ** 2), 1)
    if bmi < 18.5: category = "Underweight"
    elif 18.5 <= bmi < 25: category = "Normal Weight"
    elif 25 <= bmi < 30: category = "Overweight"
    else: category = "Obese"
    print(f"   [Wellness Agent] BMI is {bmi} ({category}).")
    if gender.lower() == 'male': bmr = 10 * weight + 6.25 * height - 5 * age + 5
    else: bmr = 10 * weight + 6.25 * height - 5 * age - 161
    tdee_maintenance = bmr * 1.375
    calories = {'maintenance': round(tdee_maintenance), 'mild_loss': round(tdee_maintenance - 300)}
    print(f"   [Wellness Agent] Calorie goal calculated: {calories}")
    exercise_type = 'cardio' if category in ['Overweight', 'Obese'] else 'strength'
    exercises = get_exercise_examples(exercise_type)
    system_prompt = f"""You are a friendly wellness coach. Based on the user's data, create a comprehensive, beginner-friendly wellness plan.

User Data:
- Age: {age}, Gender: {gender}, Height: {height}cm, Weight: {weight}kg, BMI: {bmi} ({category})
- Calorie Goal (Mild Weight Loss): {calories['mild_loss']} kcal/day
- Suggested Exercises from API: {json.dumps(exercises, indent=2)}

Generate a plan that includes:
1. A brief, positive analysis of their BMI.
2. A sample one-day Indian diet plan (Breakfast, Lunch, Dinner) for their calorie goal.
3. A simple 3-day weekly workout schedule using the suggested exercises.
4. A motivational closing statement and a clear disclaimer that this is not medical advice."""
    llm_response = call_llm(system_prompt, state['intent'])
    pattern = re.compile(r'<think>.*?</think>', re.DOTALL)
    state['result'] = re.sub(pattern, '', llm_response)
    return state

@time_agent
def holiday_planner_agent(state: AgentState) -> AgentState:
    """Creates a personalized holiday plan."""
    print("\n--- 2e. Executing Holiday Planner Agent ---")
    
    destination = state.get("destination")
    if not destination:
        state['result'] = "I need a destination to plan a holiday."
        return state
    duration_days = state.get("duration_days") or 3 
    interests = state.get("interests") or ["history", "food", "nature"] 
    month = state.get("month")
    if not month:
        state['result'] = "Please specify a month for your travel."
        return state

    coords = get_coordinates(destination)
    if not coords:
        state['result'] = f"Sorry, I couldn't find the location: {destination}"
        return state

    pois = get_points_of_interest(coords, interests)
    weather = get_historical_weather(coords, month)

    system_prompt = f"""You are a helpful travel agent. Based on the user's request and the data gathered, create an exciting and practical holiday plan.

    Travel Details:
    - Destination: {destination}
    - Duration: {duration_days} days
    - Month: {month}
    - User Interests: {', '.join(interests)}
    
    Gathered Data:
    - Expected Weather: {weather}
    - Suggested Points of Interest: {json.dumps(pois, indent=2)}

    Generate a plan that includes:
    1. A catchy title for the trip.
    2. A brief, inviting summary of the destination for that month.
    3. A simple day-by-day itinerary suggestion (e.g., Day 1: Explore..., Day 2: Visit...).
    4. A short section on local foods to try.
    5. A friendly closing statement."""
    
    llm_response = call_llm(system_prompt, state['intent'])
    pattern = re.compile(r'<think>.*?</think>', re.DOTALL)
    state['result'] = re.sub(pattern, '', llm_response)
    return state

def route_logic(state: AgentState) -> str:
    """Determines which agent to call next."""
    print(f"\n--- Routing Logic --- (Decision: '{state['intent_type']}')")
    return {
        "route": "path_agent",
        "song": "song_agent",
        "research": "research_agent",
        "wellness_plan": "wellness_agent",
        "holiday_plan": "holiday_planner_agent" 
    }.get(state['intent_type'], END)

workflow = StateGraph(AgentState)
workflow.add_node("orchestrator", orchestrator_agent)
workflow.add_node("path_agent", path_agent)
workflow.add_node("song_agent", song_agent)
workflow.add_node("research_agent", research_agent)
workflow.add_node("wellness_agent", wellness_agent)
workflow.add_node("holiday_planner_agent", holiday_planner_agent) 

workflow.set_entry_point("orchestrator")

workflow.add_conditional_edges("orchestrator", route_logic, {
    "path_agent": "path_agent",
    "song_agent": "song_agent",
    "research_agent": "research_agent",
    "wellness_agent": "wellness_agent",
    "holiday_planner_agent": "holiday_planner_agent",
    END: END
})
workflow.add_edge("path_agent", END)
workflow.add_edge("song_agent", END)
workflow.add_edge("research_agent", END)
workflow.add_edge("wellness_agent", END)
workflow.add_edge("holiday_planner_agent", END) 
app = workflow.compile()


if __name__ == "__main__":
    gpu_info = get_gpu_memory_info()
    if isinstance(gpu_info, list) and gpu_info:
        print(f"🔍 Initial GPU Memory: {gpu_info[0]['used_memory_mb']:.1f}MB / {gpu_info[0]['total_memory_mb']:.1f}MB ({gpu_info[0]['memory_usage_percent']:.1f}%)")
    else:
        print("  No GPU detected or GPU monitoring not available")
    
    print(" Multi-Agent Orchestration System (5 Agents) Initialized. What can I help you with today?")
    user_intent_input = input("Enter your Query: ")
    print("\n===================================")
    print("   Starting Agent Workflow...")
    print("===================================")

    initial_state = {"intent": user_intent_input}
    
    workflow_start_time = time.time()
    
    try:
        final_result_state = {}
        for s in app.stream(initial_state, {"recursion_limit": 10}):
            last_executed_node = list(s.keys())[0]
            print(f"\n---  Just Executed Node: '{last_executed_node}' ---")
            print("--- Current State ---")
            debug_state = {k: v for k, v in s[last_executed_node].items() if k != 'result'}
            print(json.dumps(debug_state, indent=2, default=str)) 
            final_result_state = s[last_executed_node]
            
    except Exception as e:
        print(f"\n An error occurred during workflow execution: {e}")
        final_result_state = {"result": "Workflow failed due to an unexpected error."}

    workflow_end_time = time.time()
    total_workflow_time = workflow_end_time - workflow_start_time

    gpu_info = get_gpu_memory_info()
    if isinstance(gpu_info, list) and gpu_info:
        print(f"🔍 Final GPU Memory: {gpu_info[0]['used_memory_mb']:.1f}MB / {gpu_info[0]['total_memory_mb']:.1f}MB ({gpu_info[0]['memory_usage_percent']:.1f}%)")

    print("\n===================================")
    print("   Workflow Complete!")
    print("\n--- Final Result ---")
    print(final_result_state.get('result', 'No result found.'))
    print("-----------------------------------")
    print(f" Total Workflow Time: {total_workflow_time:.2f} seconds")
    print("===================================")