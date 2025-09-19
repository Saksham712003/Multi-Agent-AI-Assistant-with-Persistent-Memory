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

# --- Imports for Memory and Database ---
from langchain.chains import ConversationChain
from langchain_openai import ChatOpenAI
from langchain.memory import ConversationBufferMemory
from langchain_community.chat_message_histories import SQLChatMessageHistory

# ===============================================================
# --- 1. Simplified Configuration ---
# ===============================================================
API_NINJAS_KEY = os.getenv("API_NINJAS_KEY", "1U21bbOr9IUh6iKcmGAt4w==lMhu3aL1Z9MRxyRm")
OPENTRIPMAP_API_KEY = os.getenv("OPENTRIPMAP_API_KEY", "5ae2e3f221c38a28845f05b6357568102e6fbcd34e7c503b7da45361")

# --- Simplified URLs and Model Names ---
YOUR_VM_URL = "http://10.10.21.6:8002/v1"
YOUR_MODEL_NAME = "unsloth/qwen3-4b-unsloth-bnb-4bit"

# --- Database Configuration ---
DATABASE_FILE_NAME = "my_chats.db"

# ===============================================================
# --- 2. Helper Functions ---
# ===============================================================

def get_llm_for_memory():
    """Creates a LangChain-compatible LLM object for the conversation memory."""
    return ChatOpenAI(
        model=YOUR_MODEL_NAME,
        openai_api_base=YOUR_VM_URL,
        openai_api_key="local-key-is-not-used",
        temperature=0.7,
        max_tokens=7000
    )

def get_gpu_memory_info():
    """Get GPU memory info from the remote Flask server on the VM."""
    remote_api_url = "http://10.10.21.6:5000/gpu-metrics"
    try:
        response = requests.get(remote_api_url, timeout=5)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException:
        return "GPU monitoring not available"

# ===============================================================
# --- 3. Monitoring, Tools, and LLM Calls ---
# ===============================================================

def time_agent(agent_func):
    """Decorator that measures the execution time of an entire agent node."""
    @wraps(agent_func)
    def wrapper(state: "AgentState") -> "AgentState":
        agent_name = agent_func.__name__
        start_time = time.time()
        result_state = agent_func(state)
        end_time = time.time()
        print(f"   [Latency Monitor] '{agent_name}' took {end_time - start_time:.2f} seconds.")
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
        print(f"   [API Latency] '{tool_name}' call took {end_time - start_time:.2f}s")
        return result
    return wrapper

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

@time_tool
def call_llm(system_prompt: str, user_prompt: str, is_json: bool = False) -> str or dict:
    print("   [LLM Called] Processing request...")
    payload = {
        "model": YOUR_MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.2 if is_json else 0.7
    }
    if is_json:
        payload["response_format"] = {"type": "json_object"}
    
    headers = {"Content-Type": "application/json"}
    
    try:
        full_url = f"{YOUR_VM_URL}/chat/completions"
        response = requests.post(full_url, json=payload, headers=headers, timeout=90)
        response.raise_for_status()
        content = response.json()['choices'][0]['message']['content']
        if is_json:
            content = re.sub(r'```json\n|\n```', '', content).strip()
            return json.loads(content)
        return content
    except (requests.exceptions.RequestException, json.JSONDecodeError, KeyError) as e:
        print(f"   [LLM Error] LLM call failed: {e}")
        return {"intent_type": "error", "details": {"reason": "LLM call failed."}} if is_json else "Sorry, I could not process the request."

# ===============================================================
# --- 4. Agent State and Graph Definition ---
# ===============================================================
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
    print("\n--- 1. Executing Orchestrator Agent ---")
    current_date_str = datetime.datetime.now().strftime("%Y-%m-%d")
    system_prompt = f"""You are an intelligent dispatcher. Analyze the user's request, classify intent, and extract information into JSON. Current date: {current_date_str}.

- intent 'route': requires 'locations'.
- intent 'song': requires 'song_name' and 'movie_name'.
- intent 'research': requires a 'topic'.
- intent 'wellness_plan': requires 'height' (cm), 'weight' (kg), 'age', 'gender'.
- intent 'holiday_plan': requires 'destination', 'duration_days', 'interests', 'month'. Resolve relative months. Nullify missing optional fields.
- intent 'error': if unclear.

Respond with: {{"intent_type": "...", "details": {{...}}}}.
"""
    llm_response = call_llm(system_prompt, state['intent'], is_json=True)
    state['intent_type'] = llm_response.get("intent_type", "error")
    state.update(llm_response.get("details", {}))
    print(f"   [Orchestrator] Intent classified as '{state['intent_type']}'.")
    return state

@time_agent
def path_agent(state: AgentState) -> AgentState:
    print("\n--- 2a. Executing Path Agent ---")
    locations = state.get('locations', [])
    if len(locations) < 2:
        state['result'] = "I need at least two locations to calculate a route."
        return state
    all_coords = [get_coordinates(loc) for loc in locations]
    if not all(c is not None for c in all_coords):
        state['result'] = "Failed to find coordinates for one or more locations."
        return state
    total_distance, total_duration = 0, 0
    for i in range(len(all_coords) - 1):
        segment_data = get_route_data(all_coords[i], all_coords[i+1])
        if segment_data:
            total_distance += segment_data["distance"]
            total_duration += segment_data["duration"]
        else:
            state['result'] = f"Could not calculate the route from {locations[i]} to {locations[i+1]}."
            return state
    hours, minutes = int(total_duration // 60), int(total_duration % 60)
    state['result'] = (f"✅ The total driving distance from {locations[0]} to {locations[-1]} is approximately **{total_distance:.2f} km**. \nEstimated travel time is **{hours} hours and {minutes} minutes**.")
    return state

@time_agent
def song_agent(state: AgentState) -> AgentState:
    print("\n--- 2b. Executing Song Agent ---")
    state['result'] = play_song_on_youtube(state.get('song_name', ''), state.get('movie_name', ''))
    return state

@time_agent
def research_agent(state: AgentState) -> AgentState:
    print("\n--- 2c. Executing Research Agent ---")
    state['result'] = search_google_scholar(state.get('topic', ''))
    return state

@time_agent
def wellness_agent(state: AgentState) -> AgentState:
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
    if gender.lower() == 'male': bmr = 10 * weight + 6.25 * height - 5 * age + 5
    else: bmr = 10 * weight + 6.25 * height - 5 * age - 161
    calories = round(bmr * 1.375 - 300)
    exercise_type = 'cardio' if category in ['Overweight', 'Obese'] else 'strength'
    exercises = get_exercise_examples(exercise_type)
    system_prompt = f"""You are a wellness coach. Create a comprehensive, beginner-friendly wellness plan.
User Data: Age: {age}, Gender: {gender}, Height: {height}cm, Weight: {weight}kg, BMI: {bmi} ({category}), Calorie Goal: {calories} kcal/day, Suggested Exercises: {json.dumps(exercises)}.
Generate a plan including: 1. A brief BMI analysis. 2. A sample one-day Indian diet plan. 3. A simple 3-day weekly workout schedule. 4. A motivational closing and disclaimer."""
    llm_response = call_llm(system_prompt, state['intent'])
    state['result'] = llm_response
    return state

@time_agent
def holiday_planner_agent(state: AgentState) -> AgentState:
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
    system_prompt = f"""You are a travel agent. Create a practical holiday plan.
Travel Details: Destination: {destination}, Duration: {duration_days} days, Month: {month}, Interests: {', '.join(interests)}.
Gathered Data: Expected Weather: {weather}, Suggested POIs: {json.dumps(pois)}.
Generate a plan with: 1. A catchy title. 2. A brief summary. 3. A day-by-day itinerary. 4. Local foods to try. 5. A friendly closing."""
    llm_response = call_llm(system_prompt, state['intent'])
    state['result'] = llm_response
    return state

def route_logic(state: AgentState) -> str:
    print(f"\n--- Routing Logic --- (Decision: '{state['intent_type']}')")
    return {
        "route": "path_agent", "song": "song_agent", "research": "research_agent",
        "wellness_plan": "wellness_agent", "holiday_plan": "holiday_planner_agent"
    }.get(state['intent_type'], END)

# ===============================================================
# --- 5. Main Conversational Loop with Database ---
# ===============================================================
def main():
    """Sets up the conversational loop, memory, and database connection."""
    workflow = StateGraph(AgentState)
    workflow.add_node("orchestrator", orchestrator_agent)
    workflow.add_node("path_agent", path_agent)
    workflow.add_node("song_agent", song_agent)
    workflow.add_node("research_agent", research_agent)
    workflow.add_node("wellness_agent", wellness_agent)
    workflow.add_node("holiday_planner_agent", holiday_planner_agent)
    workflow.set_entry_point("orchestrator")
    workflow.add_conditional_edges("orchestrator", route_logic, {
        "path_agent": "path_agent", "song_agent": "song_agent", "research_agent": "research_agent",
        "wellness_agent": "wellness_agent", "holiday_planner_agent": "holiday_planner_agent", END: END
    })
    workflow.add_edge("path_agent", END)
    workflow.add_edge("song_agent", END)
    workflow.add_edge("research_agent", END)
    workflow.add_edge("wellness_agent", END)
    workflow.add_edge("holiday_planner_agent", END)
    app = workflow.compile()

    llm_for_memory = get_llm_for_memory()
    session_id = input("Please enter a Session ID to load or start a new chat: ")
    print("--------------------------------------------------")
    
    history = SQLChatMessageHistory(
        session_id=session_id, connection_string=f"sqlite:///{DATABASE_FILE_NAME}"
    )
    
    memory = ConversationBufferMemory(chat_memory=history)
    conversation = ConversationChain(llm=llm_for_memory, memory=memory, verbose=False)
    
    print(f"✅ Multi-Agent System Initialized. Session '{session_id}' is active.")
    print("What can I help you with today? (Type 'exit' or 'quit' to end)")
    
    while True:
        user_input = input("\nEnter your Query: ")
        if user_input.lower() in ["quit", "exit"]:
            print("Goodbye!")
            break

        print("\n🧠 Thinking with memory...")
        standalone_query = conversation.predict(input=user_input)
        print(f"   Standalone Query for Agent: \"{standalone_query}\"")
        
        initial_state = {"intent": standalone_query}
        
        print("\n===================================")
        print("   Starting Agent Workflow...")
        print("===================================")
        
        final_result_state = {}
        try:
            for s in app.stream(initial_state, {"recursion_limit": 10}):
                last_executed_node = list(s.keys())[0]
                print(f"\n---  Node Executed: '{last_executed_node}' ---")
                final_result_state = s[last_executed_node]
        except Exception as e:
            print(f"\nAn error occurred during workflow execution: {e}")
            final_result_state = {"result": "Workflow failed due to an unexpected error."}

        result = final_result_state.get('result', 'No result found.')
        
        print("\n===================================")
        print("   Workflow Complete!")
        print("\n--- Final Result ---")
        print(result)
        print("===================================")

        memory.save_context({"input": user_input}, {"output": result})

if __name__ == "__main__":
    main()