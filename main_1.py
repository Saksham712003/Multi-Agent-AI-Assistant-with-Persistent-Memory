import requests
import json
from typing import TypedDict
from langchain_core.pydantic_v1 import BaseModel, Field
from langgraph.graph import StateGraph, END
import time
import webbrowser
import urllib.parse

YOUR_BASE_URL = "http://10.10.21.6:8001/v1/chat/completions"
YOUR_MODEL_NAME = "Qwen/Qwen3-30B-A3B-GPTQ-Int4"



def get_coordinates(location: str) -> dict:
    """Calls the OpenStreetMap Nominatim API to get coordinates for a location."""
    print(f"   [Tool Called] Nominatim API: Fetching coordinates for '{location}'...")
    start_time = time.time()
    url = f"https://nominatim.openstreetmap.org/search?q={location}&format=json"
    headers = {'User-Agent': 'AgenticWorkflow/1.0'}
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()
        if data:
            coords = {"lat": float(data[0]["lat"]), "lon": float(data[0]["lon"])}
            print(f"   [Tool Success] Found coordinates: {coords} in {time.time() - start_time:.2f}s")
            return coords
    except requests.exceptions.RequestException as e:
        print(f"   [Tool Error] API request failed: {e}")
    return None

def get_optimal_route(coords1: dict, coords2: dict) -> str:
    """Calls the Open Source Routing Machine (OSRM) API to get the route details."""
    print(f"   [Tool Called] OSRM API: Calculating route...")
    start_time = time.time()
    coords_str = f"{coords1['lon']},{coords1['lat']};{coords2['lon']},{coords2['lat']}"
    url = f"http://router.project-osrm.org/route/v1/driving/{coords_str}?overview=false"
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        if data['code'] == 'Ok':
            route_info = data['routes'][0]
            distance_km = route_info['distance'] / 1000
            duration_min = route_info['duration'] / 60
            result = (f"The optimal driving distance is {distance_km:.2f} km. "
                      f"Estimated travel time is approximately {duration_min:.0f} minutes.")
            print(f"   [Tool Success] Route calculated in {time.time() - start_time:.2f}s.")
            return result
    except requests.exceptions.RequestException as e:
        print(f"   [Tool Error] API request failed: {e}")
    return "Could not calculate the route."

def play_song_on_youtube(song_name: str, movie_name: str) -> str:
    """Opens a YouTube search for the given song and movie."""
    print(f"   [Tool Called] YouTube: Searching for '{song_name}' from '{movie_name}'...")
    query = f"{song_name} {movie_name} song"
    encoded_query = urllib.parse.quote_plus(query)
    url = f"https://www.youtube.com/results?search_query={encoded_query}"
    
    try:
        webbrowser.open(url)
        result_message = f"✅ Opening YouTube to play '{song_name}' from the movie '{movie_name}'."
        print(f"   [Tool Success] {result_message}")
        return result_message
    except Exception as e:
        error_message = f"Could not open web browser: {e}"
        print(f"   [Tool Error] {error_message}")
        return error_message



def call_llm_with_requests(prompt: str) -> dict:
    """Calls the LLM using direct requests and expects a JSON object response."""
    
    system_prompt = """You are an intelligent dispatcher. Your job is to analyze the user's request and classify their intent as either 'route' or 'song'.
Based on the classification, you must extract the relevant information.

- If the intent is 'route', extract 'start_point' and 'end_point'.
- If the intent is 'song', extract 'song_name' and 'movie_name'.
- If the intent is unclear, respond with {"intent_type": "error", "details": {"reason": "Could not determine intent."}}.

Always respond with a single, valid JSON object with two keys: "intent_type" and "details".
Example for route: {"intent_type": "route", "details": {"start_point": "Delhi", "end_point": "Mumbai"}}
Example for song: {"intent_type": "song", "details": {"song_name": "Chaiyya Chaiyya", "movie_name": "Dil Se"}}"""

    payload = {
        "model": YOUR_MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.0,
        "max_tokens": 150,
        "response_format": {"type": "json_object"}
    }
    headers = {"Content-Type": "application/json"}

    try:
        response = requests.post(YOUR_BASE_URL, json=payload, headers=headers, timeout=60)
        if response.status_code == 200:
            content = response.json()['choices'][0]['message']['content']
            return json.loads(content)
        else:
            print(f"   [LLM Error] HTTP {response.status_code}: {response.text}")
    except requests.exceptions.RequestException as e:
        print(f"   [LLM Error] Request failed: {e}")
    
    return {"intent_type": "error", "details": {"reason": "LLM call failed."}}




class AgentState(TypedDict):
    intent: str      
    intent_type: str 
    start_point: str
    end_point: str
    song_name: str
    movie_name: str
    result: str      

def orchestrator_agent(state: AgentState) -> AgentState:
    """
    Acts as a router. Calls the LLM to classify the intent and extract relevant entities.
    Populates the state for the next agent to use.
    """
    print("\n--- 1. Executing Orchestrator Agent ---")
    
    user_request = state['intent']
    print(f"Analyzing user intent: '{user_request}'")
    
    
    llm_response = call_llm_with_requests(user_request)
    
    intent_type = llm_response.get("intent_type", "error")
    details = llm_response.get("details", {})
    
    state['intent_type'] = intent_type
    
    if intent_type == 'route':
        state['start_point'] = details.get('start_point', '').strip()
        state['end_point'] = details.get('end_point', '').strip()
        print(f"   [Orchestrator] Intent classified as 'route'. Start: '{state['start_point']}', End: '{state['end_point']}'")
        if not state['start_point'] or not state['end_point']:
             state['result'] = "I understood you want a route, but couldn't identify the start and end points."
             state['intent_type'] = 'error'
    
    elif intent_type == 'song':
        state['song_name'] = details.get('song_name', '').strip()
        state['movie_name'] = details.get('movie_name', '').strip()
        print(f"   [Orchestrator] Intent classified as 'song'. Song: '{state['song_name']}', Movie: '{state['movie_name']}'")
        if not state['song_name']:
             state['result'] = "I understood you want a song, but couldn't identify the song name."
             state['intent_type'] = 'error'

    else:
        reason = details.get('reason', 'I could not understand your request. Please rephrase.')
        state['result'] = reason
        print(f"   [Orchestrator] Intent classified as 'error'. Reason: {reason}")
        
    print("--- Orchestrator Agent Complete ---")
    return state

def path_agent(state: AgentState) -> AgentState:
    """Uses the real API tools to find the path."""
    print("\n--- 2a. Executing Path Agent ---")
    start = state['start_point']
    end = state['end_point']
    
    start_coords = get_coordinates(start)
    end_coords = get_coordinates(end)
    
    if start_coords and end_coords:
        state['result'] = get_optimal_route(start_coords, end_coords)
    else:
        state['result'] = "Failed to find coordinates for one or both locations."
    
    print("--- Path Agent Complete ---")
    return state

def song_agent(state: AgentState) -> AgentState:
    """Uses the YouTube tool to play a song."""
    print("\n--- 2b. Executing Song Agent ---")
    song = state['song_name']
    movie = state['movie_name']
    
    state['result'] = play_song_on_youtube(song, movie)
    
    print("--- Song Agent Complete ---")
    return state



def route_logic(state: AgentState) -> str:
    """This function determines which agent to call next based on the intent."""
    print(f"\n--- Routing Logic ---")
    print(f"   Decision based on intent_type: '{state['intent_type']}'")
    if state['intent_type'] == "route":
        return "path_agent"
    elif state['intent_type'] == "song":
        return "song_agent"
    else:
        return END

workflow = StateGraph(AgentState)


workflow.add_node("orchestrator", orchestrator_agent)
workflow.add_node("path_agent", path_agent)
workflow.add_node("song_agent", song_agent)

workflow.set_entry_point("orchestrator")

workflow.add_conditional_edges(
    "orchestrator",
    route_logic,
    {
        "path_agent": "path_agent",
        "song_agent": "song_agent",
        END: END
    }
)


workflow.add_edge("path_agent", END)
workflow.add_edge("song_agent", END)

app = workflow.compile()



user_intent_input = input("Enter your Query:")


print("===================================")
print("Starting Agent Workflow...")
print("===================================")

initial_state = {"intent": user_intent_input}
start_time = time.time()

final_result_state = None
for s in app.stream(initial_state):
    last_executed_node = list(s.keys())[0]
    final_result_state = s[last_executed_node]

total_time = time.time() - start_time
print("\n===================================")
print("✅ Workflow Complete!")
print(f"Final Result: {final_result_state['result']}")
print(f"Total Time Taken: {total_time:.2f} seconds")
print("===================================")