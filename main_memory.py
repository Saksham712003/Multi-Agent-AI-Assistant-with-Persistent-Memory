import requests
import json
import time
from typing import TypedDict, List

from langchain_core.pydantic_v1 import BaseModel, Field
from langchain.chains import ConversationChain
from langchain.memory import ConversationBufferWindowMemory
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END

# ===============================================================
# --- 1. Configuration: Set your VM and Model details here ---
# ===============================================================

YOUR_VM_URL = "http://10.10.21.6:8002/v1"
YOUR_MODEL_NAME = "unsloth/qwen3-4b-unsloth-bnb-4bit"

# ===============================================================
# --- 2. LangChain LLM Setup for Memory ---
# ===============================================================

def get_llm():
    return ChatOpenAI(
        model=YOUR_MODEL_NAME,
        openai_api_base=YOUR_VM_URL,
        openai_api_key="local-key-is-not-used",
        temperature=0.1,
        max_tokens=100
    )

# ===============================================================
# --- 3. Pydantic Model & External API Tools ---
# ===============================================================

class RoutePlan(BaseModel):
    locations: List[str] = Field(description="An ordered list of locations for the route, from start to finish.")
    route_type: str = Field(description="The type of route profile, e.g., 'driving', 'walking', 'terrain'. Defaults to 'driving' if not specified.", default="driving")

def get_coordinates(location: str) -> dict:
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

def get_route_data(coords1: dict, coords2: dict, profile: str = "driving") -> dict:
    supported_profiles = ["driving", "foot", "bike"]
    if profile not in supported_profiles:
        print(f"   [Tool Warning] Unsupported profile '{profile}'. Defaulting to 'driving'.")
        profile = "driving"
    print(f"   [Tool Called] OSRM API: Calculating route segment using '{profile}' profile...")
    start_time = time.time()
    coords_str = f"{coords1['lon']},{coords1['lat']};{coords2['lon']},{coords2['lat']}"
    url = f"http://router.project-osrm.org/route/v1/{profile}/{coords_str}?overview=false"
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        if data['code'] == 'Ok':
            route_info = data['routes'][0]
            distance_km = route_info['distance'] / 1000
            duration_min = route_info['duration'] / 60
            result = {"distance": distance_km, "duration": duration_min}
            print(f"   [Tool Success] Route segment calculated in {time.time() - start_time:.2f}s.")
            return result
    except requests.exceptions.RequestException as e:
        print(f"   [Tool Error] API request failed: {e}")
    return None

# ===============================================================
# --- 4. Raw LLM Call for Orchestrator Agent ---
# ===============================================================

def call_llm_with_requests(prompt: str) -> dict:
    payload = {
        "model": YOUR_MODEL_NAME,
        "messages": [
            {"role": "system", "content": "You are an expert assistant that extracts location and routing information. Your job is to identify all locations and the route type (e.g., car, walking). Return a JSON object with 'locations' (an ordered list) and 'route_type'. The route_type should be a single keyword like 'driving', 'foot', or 'bike'. Default to 'driving'. Always respond with valid JSON."},
            {"role": "user", "content": prompt}
        ],
         "temperature": 0.1,           # Focused
        "max_tokens": 60,             # Tight limit  
        "top_p": 0.6,                # Decisive choices
        "presence_penalty": 0.7,      # Avoid repetition
        "stop": ["\n", "Note:", "Additionally:"],  # Stop elaboration
        "response_format": {"type": "json_object"}
    }
    headers = {"Content-Type": "application/json"}
    try:
        response = requests.post(f"{YOUR_VM_URL}/chat/completions", json=payload, headers=headers, timeout=60)
        response.raise_for_status()
        content = response.json()['choices'][0]['message']['content']
        return json.loads(content)
    except (requests.exceptions.RequestException, json.JSONDecodeError, KeyError) as e:
        print(f"   [LLM Error] Failed to get valid JSON from LLM: {e}")
        return {"locations": [], "route_type": "driving"}

# ===============================================================
# --- 5. Agent State and Graph Definition ---
# ===============================================================

class AgentState(TypedDict):
    intent: str
    locations: List[str]
    route_type: str
    result: str

def orchestrator_agent(state: AgentState) -> AgentState:
    print("\n--- Executing Orchestrator Agent ---")
    extracted_data = call_llm_with_requests(state['intent'])
    locations = extracted_data.get('locations', [])
    route_type = extracted_data.get('route_type', 'driving').lower()
    state['locations'] = locations
    state['route_type'] = route_type
    print(f"LLM Extracted Locations: {locations}")
    print(f"LLM Extracted Route Type: {route_type}")
    if len(locations) < 2:
        state['result'] = "I'm sorry, I need at least a starting point and a destination to plan a route."
    print("--- Orchestrator Agent Complete ---")
    return state

def path_agent(state: AgentState) -> AgentState:
    print("\n--- Executing Path Agent ---")
    if state.get('result'):
        print("--- Path Agent Skipped due to previous error ---")
        return state
    locations = state['locations']
    route_type = state.get('route_type', 'driving')
    all_coords = [get_coordinates(loc) for loc in locations]
    if not all(all_coords):
        failed_locs = [locations[i] for i, coord in enumerate(all_coords) if not coord]
        state['result'] = f"Failed to find coordinates for: {', '.join(failed_locs)}."
        print("--- Path Agent Failed ---")
        return state
    total_distance = 0
    total_duration = 0
    for i in range(len(all_coords) - 1):
        start_loc_name, end_loc_name = locations[i], locations[i+1]
        print(f"\nCalculating leg {i+1}: from '{start_loc_name}' to '{end_loc_name}'")
        segment_data = get_route_data(all_coords[i], all_coords[i+1], profile=route_type)
        if segment_data:
            total_distance += segment_data["distance"]
            total_duration += segment_data["duration"]
        else:
            state['result'] = f"Could not calculate the route from {start_loc_name} to {end_loc_name}."
            print("--- Path Agent Failed ---")
            return state
    waypoints = " via " + ", ".join(locations[1:-1]) if len(locations) > 2 else ""
    final_profile_used = "driving" if route_type not in ["driving", "foot", "bike"] else route_type
    state['result'] = (f"✅ The total **{final_profile_used}** distance from {locations[0]} to {locations[-1]}{waypoints} is approximately **{total_distance:.2f} km**. \nEstimated total travel time is **{total_duration:.0f} minutes**.")
    print("--- Path Agent Complete ---")
    return state

# ===============================================================
# --- 6. Conversational Loop with Memory ---
# ===============================================================

def main():
    workflow = StateGraph(AgentState)
    workflow.add_node("orchestrator", orchestrator_agent)
    workflow.add_node("path_agent", path_agent)
    workflow.set_entry_point("orchestrator")
    workflow.add_edge("orchestrator", "path_agent")
    workflow.add_edge("path_agent", END)
    app = workflow.compile()
    
    llm = get_llm()
    # MODIFIED: Changed the memory type to one that doesn't count tokens
    # 'k' is the number of past interactions (user + AI) to remember.
    memory = ConversationBufferWindowMemory(k=5)
    
    conversation = ConversationChain(llm=llm, memory=memory, verbose=False)
    
    print("Hi! I'm your route planning assistant. How can I help you today?")
    print("Type 'exit' or 'quit' to end the conversation.")
    
    while True:
        user_input = input("\nYou: ")
        if user_input.lower() in ["quit", "exit"]:
            print("Goodbye!")
            break
            
        standalone_query = conversation.predict(input=user_input)
        print(f"\n🧠 Standalone query for agent: \"{standalone_query}\"")
        
        agent_input = {"intent": standalone_query}

        print("--- Starting Agent Workflow ---")
        start_time = time.time()
        final_state = None
        for s in app.stream(agent_input):
            final_state = s
        end_time = time.time()
        
        result = final_state['path_agent'].get('result', 'Sorry, I encountered an error.')
        
        print("\n===================================")
        print("Assistant:")
        print(result)
        print(f"\nTotal Time Taken: {end_time - start_time:.2f} seconds")
        print("===================================\n")
        
        # The ConversationChain's memory will now be updated automatically
        # because the 'predict' method handles both input and output saving.
        # No manual saving is needed for this memory type.

# ===============================================================
# --- 7. Main Execution ---
# ===============================================================

if __name__ == "__main__":
    main()