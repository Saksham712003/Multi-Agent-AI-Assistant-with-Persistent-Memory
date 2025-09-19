# import requests
# import json
# from typing import TypedDict
# from langchain_core.pydantic_v1 import BaseModel, Field
# from langgraph.graph import StateGraph, END
# import time

# YOUR_BASE_URL = "http://10.10.21.6:8001/v1/chat/completions"
# YOUR_MODEL_NAME = "Qwen/Qwen3-30B-A3B-GPTQ-Int4"

# # --- 1. Pydantic Model for Structured LLM Output ---
# class ExtractedInfo(BaseModel):
#     """Extracted start and end points for a route calculation."""
#     start_point: str = Field(description="The starting location of the route.")
#     end_point: str = Field(description="The destination of the route.")

# # --- 2. Real External API Tools ---
# def get_coordinates(location: str) -> dict:
#     """Calls the OpenStreetMap Nominatim API to get coordinates for a location."""
#     print(f"   [Tool Called] Nominatim API: Fetching coordinates for '{location}'...")
#     start=time.time()
#     url = f"https://nominatim.openstreetmap.org/search?q={location}&format=json"
#     headers = {'User-Agent': 'AgenticWorkflow/1.0'}
#     try:
#         response = requests.get(url, headers=headers)
#         response.raise_for_status()
#         data = response.json()
#         if data:
#             coords = {"lat": float(data[0]["lat"]), "lon": float(data[0]["lon"])}
#             print(f"   [Tool Success] Found coordinates: {coords}")
#             print("time taken :", time.time()-start)
#             return coords 
#     except requests.exceptions.RequestException as e:
#         print(f"   [Tool Error] API request failed: {e}")
#     return None

# def get_optimal_route(coords1: dict, coords2: dict) -> str:
#     """Calls the Open Source Routing Machine (OSRM) API to get the route details."""
#     print(f"   [Tool Called] OSRM API: Calculating route...")
#     s=time.time()
#     coords_str = f"{coords1['lon']},{coords1['lat']};{coords2['lon']},{coords2['lat']}"
#     url = f"http://router.project-osrm.org/route/v1/driving/{coords_str}?overview=false"
#     try:
#         response = requests.get(url)
#         response.raise_for_status()
#         data = response.json()
#         if data['code'] == 'Ok':
#             route_info = data['routes'][0]
#             distance_km = route_info['distance'] / 1000
#             duration_min = route_info['duration'] / 60
#             result = (f"The optimal driving distance is {distance_km:.2f} km. "
#                       f"Estimated travel time is approximately {duration_min:.0f} minutes.")
#             print("   [Tool Success] Route calculated.")
#             print("total time taken:",time.time()-s)
#             return result
#     except requests.exceptions.RequestException as e:
#         print(f"   [Tool Error] API request failed: {e}")
#     return "Could not calculate the route."

# # --- 3. Enhanced LLM Call using Requests ---
# def call_llm_with_requests(prompt: str) -> dict:
#     """Calls the LLM using direct requests for better control and response handling."""
#     payload = {
#         "model": YOUR_MODEL_NAME,
#         "messages": [
#             {
#                 "role": "system",
#                 "content": """You are a helpful assistant that extracts location information from user requests. 
#                 Always respond with valid JSON containing 'start_point' and 'end_point' fields.
#                 Example: {"start_point": "Gurugram", "end_point": "Agra"}"""
#             },
#             {
#                 "role": "user",
#                 "content": prompt
#             }
#         ],
#         "temperature": 0.1,
#         "max_tokens": 100,
#         "response_format": {"type": "json_object"}
#     }

#     headers = {
#         "Content-Type": "application/json"
#     }

#     try:
#         response = requests.post(
#             YOUR_BASE_URL,
#             json=payload,
#             headers=headers,
#             timeout=60
#         )
        
#         if response.status_code == 200:
#             response_data = response.json()
#             if 'choices' in response_data and len(response_data['choices']) > 0:
#                 content = response_data['choices'][0]['message']['content']
#                 try:
#                     return json.loads(content)
#                 except json.JSONDecodeError:
#                     print(f"   [LLM Error] Invalid JSON response: {content}")
#                     # Try to extract locations from text response as fallback
#                     return extract_locations_from_text(content)
#             else:
#                 print(f"   [LLM Error] No choices in response: {response_data}")
#         else:
#             print(f"   [LLM Error] HTTP {response.status_code}: {response.text}")
            
#     except requests.exceptions.RequestException as e:
#         print(f"   [LLM Error] Request failed: {e}")
    
#     return {"start_point": "", "end_point": ""}

# def extract_locations_from_text(text: str) -> dict:
#     """Fallback method to extract locations from text response."""
#     # Simple heuristic extraction
#     locations = {"start_point": "", "end_point": ""}
#     text_lower = text.lower()
    
#     # Look for common patterns
#     if "from" in text_lower and "to" in text_lower:
#         parts = text_lower.split("from")[1].split("to")
#         if len(parts) == 2:
#             locations["start_point"] = parts[0].strip().title()
#             locations["end_point"] = parts[1].strip().title()
    
#     return locations

# # --- 4. Agent State and Nodes ---
# class AgentState(TypedDict):
#     intent: str
#     start_point: str
#     end_point: str
#     result: str

# def orchestrator_agent(state: AgentState) -> AgentState:
#     """Uses direct requests to call your LLM for better results."""
#     print("\n--- Executing Orchestrator Agent (with Direct LLM Call) ---")
    
#     prompt = f"Please extract the start and end locations from the following user request: '{state['intent']}'. Respond with JSON containing 'start_point' and 'end_point'."
    
#     try:
#         extracted_data = call_llm_with_requests(prompt)
#         state['start_point'] = extracted_data.get('start_point', '').strip()
#         state['end_point'] = extracted_data.get('end_point', '').strip()
        
#         print(f"LLM Extracted - Start: '{state['start_point']}', End: '{state['end_point']}'")
        
#         # Validate extraction
#         if not state['start_point'] or not state['end_point']:
#             state['result'] = "I'm sorry, I couldn't understand the start and end locations in your request."
            
#     except Exception as e:
#         print(f"LLM extraction failed: {e}")
#         state['result'] = "I'm sorry, I encountered an error processing your request."

#     print("--- Orchestrator Agent Complete ---")
#     return state

# def path_agent(state: AgentState) -> AgentState:
#     """Uses the real API tools to find the path."""
#     print("\n--- Executing Path Agent (with real APIs) ---")
#     if state.get('result'):
#         print("--- Path Agent Skipped due to previous error ---")
#         return state

#     start = state['start_point']
#     end = state['end_point']
    
#     if not start or not end:
#         state['result'] = "Could not extract valid start and end locations."
#         print("--- Path Agent Failed ---")
#         return state
    
#     start_coords = get_coordinates(start)
#     end_coords = get_coordinates(end)
    
#     if start_coords and end_coords:
#         route_result = get_optimal_route(start_coords, end_coords)
#         state['result'] = route_result
#         print("--- Path Agent Complete ---")
#     else:
#         state['result'] = "Failed to find coordinates for one or both locations."
#         print("--- Path Agent Failed ---")
        
#     return state

# # --- 5. Graph Definition and Execution ---
# workflow = StateGraph(AgentState)
# workflow.add_node("orchestrator", orchestrator_agent)
# workflow.add_node("path_agent", path_agent)
# workflow.set_entry_point("orchestrator")
# workflow.add_edge("orchestrator", "path_agent")
# workflow.add_edge("path_agent", END)
# app = workflow.compile()

# # Execute with user intent
# user_intent = {
#     "intent": input()
# }
# print("--- Starting Agent Workflow ---")
# start_time=time.time()
# final_state = None
# for s in app.stream(user_intent):
#     final_state = s
# end_time=time.time()
# total_time=end_time-start_time
# print("\n\n===================================")
# print("✅ Workflow Complete. Final Result:")
# print(final_state['path_agent']['result'])
# print("Total Time Taken :",total_time)
# print("===================================")



# import requests
# import json
# from typing import TypedDict, List
# from langchain_core.pydantic_v1 import BaseModel, Field
# from langgraph.graph import StateGraph, END
# import time

# # --- Configuration (Update with your details) ---
# # YOUR_BASE_URL = "http://10.10.21.6:8001/v1/chat/completions"
# # YOUR_MODEL_NAME = "Qwen/Qwen3-30B-A3B-GPTQ-Int4"
# YOUR_BASE_URL = "http://10.10.21.6:11434/v1/chat/completions"
# YOUR_MODEL_NAME = "qwen3:30b"
# # --- 1. Pydantic Model for a Flexible Route Plan (MODIFIED) ---
# class RoutePlan(BaseModel):
#     """Extracted list of locations for a multi-point route calculation."""
#     locations: List[str] = Field(
#         description="An ordered list of locations for the route, from start to finish. For example, a trip from Delhi to Jaipur via Agra would be ['Delhi', 'Agra', 'Jaipur']."
#     )

# # --- 2. Real External API Tools (MODIFIED for reusability) ---
# def get_coordinates(location: str) -> dict:
#     """Calls the OpenStreetMap Nominatim API to get coordinates for a location."""
#     print(f"   [Tool Called] Nominatim API: Fetching coordinates for '{location}'...")
#     start_time = time.time()
#     url = f"https://nominatim.openstreetmap.org/search?q={location}&format=json"
#     headers = {'User-Agent': 'AgenticWorkflow/1.0'}
#     try:
#         response = requests.get(url, headers=headers)
#         response.raise_for_status()
#         data = response.json()
#         if data:
#             coords = {"lat": float(data[0]["lat"]), "lon": float(data[0]["lon"])}
#             print(f"   [Tool Success] Found coordinates: {coords} in {time.time() - start_time:.2f}s")
#             return coords
#     except requests.exceptions.RequestException as e:
#         print(f"   [Tool Error] API request failed: {e}")
#     return None

# def get_route_data(coords1: dict, coords2: dict) -> dict:
#     """
#     Calls OSRM API and returns route details as a dictionary.
#     Returns {'distance': km, 'duration': minutes} on success, None on failure.
#     """
#     print(f"   [Tool Called] OSRM API: Calculating route segment...")
#     start_time = time.time()
#     coords_str = f"{coords1['lon']},{coords1['lat']};{coords2['lon']},{coords2['lat']}"
#     url = f"http://router.project-osrm.org/route/v1/driving/{coords_str}?overview=false"
#     try:
#         response = requests.get(url)
#         response.raise_for_status()
#         data = response.json()
#         if data['code'] == 'Ok':
#             route_info = data['routes'][0]
#             distance_km = route_info['distance'] / 1000
#             duration_min = route_info['duration'] / 60
#             result = {"distance": distance_km, "duration": duration_min}
#             print(f"   [Tool Success] Route segment calculated in {time.time() - start_time:.2f}s.")
#             return result
#     except requests.exceptions.RequestException as e:
#         print(f"   [Tool Error] API request failed: {e}")
#     return None

# # --- 3. Enhanced LLM Call (MODIFIED for the new model) ---
# def call_llm_with_requests(prompt: str) -> dict:
#     """Calls the LLM to extract an ordered list of locations."""
#     payload = {
#         "model": YOUR_MODEL_NAME,
#         "messages": [
#             {
#                 "role": "system",
#                 "content": """You are an expert assistant that extracts location information from user requests for a route calculation.
#                 Your job is to identify all locations mentioned and return them as an ordered list in a JSON object.
#                 The list should start with the origin, include all waypoints in order, and end with the final destination.
                
#                 Examples:
#                 - User: "How to get from Mumbai to Pune?" -> {"locations": ["Mumbai", "Pune"]}
#                 - User: "I want to drive from Delhi to Jaipur via Agra" -> {"locations": ["Delhi", "Agra", "Jaipur"]}
#                 - User: "Plan a road trip from Chennai to Bangalore, stopping at Vellore and Krishnagiri" -> {"locations": ["Chennai", "Vellore", "Krishnagiri", "Bangalore"]}
                
#                 Always respond with a valid JSON object with a single key 'locations'.
#                 """
#             },
#             {
#                 "role": "user",
#                 "content": prompt
#             }
#         ],
#         "temperature": 0.0,
#         "max_tokens": 150,
#         "response_format": {"type": "json_object"}
#     }
#     headers = {"Content-Type": "application/json"}
#     try:
#         response = requests.post(YOUR_BASE_URL, json=payload, headers=headers, timeout=60)
#         response.raise_for_status()
#         content = response.json()['choices'][0]['message']['content']
#         return json.loads(content)
#     except (requests.exceptions.RequestException, json.JSONDecodeError, KeyError) as e:
#         print(f"   [LLM Error] Failed to get valid JSON from LLM: {e}")
#         return {"locations": []}

# # --- 4. Agent State and Nodes (MODIFIED) ---
# class AgentState(TypedDict):
#     intent: str
#     locations: List[str] # Changed from start/end_point
#     result: str

# def orchestrator_agent(state: AgentState) -> AgentState:
#     """Uses the LLM to extract the full list of locations from the user's intent."""
#     print("\n--- Executing Orchestrator Agent ---")
#     extracted_data = call_llm_with_requests(state['intent'])
#     locations = extracted_data.get('locations', [])
#     state['locations'] = locations
    
#     print(f"LLM Extracted Locations: {locations}")
    
#     # Validate that we have at least a start and end point
#     if len(locations) < 2:
#         state['result'] = "I'm sorry, I need at least a starting point and a destination to plan a route."
        
#     print("--- Orchestrator Agent Complete ---")
#     return state

# def path_agent(state: AgentState) -> AgentState:
#     """Calculates the full multi-leg journey by calling tools in a loop."""
#     print("\n--- Executing Path Agent ---")
#     if state.get('result'): # Skip if orchestrator already set an error
#         print("--- Path Agent Skipped due to previous error ---")
#         return state

#     locations = state['locations']
    
#     # 1. Get coordinates for all locations first
#     all_coords = [get_coordinates(loc) for loc in locations]
#     if not all(all_coords):
#         failed_locs = [locations[i] for i, coord in enumerate(all_coords) if not coord]
#         state['result'] = f"Failed to find coordinates for: {', '.join(failed_locs)}."
#         print("--- Path Agent Failed ---")
#         return state

#     # 2. Calculate each leg of the journey and sum the results
#     total_distance = 0
#     total_duration = 0
    
#     for i in range(len(all_coords) - 1):
#         start_loc_name = locations[i]
#         end_loc_name = locations[i+1]
#         print(f"\nCalculating leg {i+1}: from '{start_loc_name}' to '{end_loc_name}'")
        
#         segment_data = get_route_data(all_coords[i], all_coords[i+1])
        
#         if segment_data:
#             total_distance += segment_data["distance"]
#             total_duration += segment_data["duration"]
#         else:
#             state['result'] = f"Could not calculate the route from {start_loc_name} to {end_loc_name}."
#             print("--- Path Agent Failed ---")
#             return state

#     # 3. Format the final result
#     waypoints = " via " + ", ".join(locations[1:-1]) if len(locations) > 2 else ""
#     state['result'] = (
#         f"✅ The total driving distance from {locations[0]} to {locations[-1]}{waypoints} "
#         f"is approximately **{total_distance:.2f} km**. \n"
#         f"Estimated total travel time is **{total_duration:.0f} minutes**."
#     )
#     print("--- Path Agent Complete ---")
#     return state

# # --- 5. Graph Definition and Execution (No changes needed here) ---
# workflow = StateGraph(AgentState)
# workflow.add_node("orchestrator", orchestrator_agent)
# workflow.add_node("path_agent", path_agent)
# workflow.set_entry_point("orchestrator")
# workflow.add_edge("orchestrator", "path_agent")
# workflow.add_edge("path_agent", END)
# app = workflow.compile()

# # --- Example Execution ---
# print("Please enter your route query (e.g., 'route from Delhi to Jaipur via Agra'):")
# user_input = input()
# user_intent = {"intent": user_input}

# print("\n--- Starting Agent Workflow ---")
# start_time = time.time()
# final_state = None
# for s in app.stream(user_intent):
#     final_state = s
# end_time = time.time()
# total_time = end_time - start_time

# print("\n\n===================================")
# print("✅ Workflow Complete. Final Result:")
# print(final_state['path_agent']['result'])
# print(f"Total Time Taken: {total_time:.2f} seconds")
# print("===================================\n")




import requests
import json
from typing import TypedDict, List
from langchain_core.pydantic_v1 import BaseModel, Field
from langgraph.graph import StateGraph, END
import time

# --- Configuration ---
# YOUR_BASE_URL = "http://10.10.21.6:11434/v1/chat/completions"
# YOUR_MODEL_NAME = "qwen3:30b"

YOUR_BASE_URL = "http://10.10.21.6:8001/v1/chat/completions"
YOUR_MODEL_NAME = "Qwen/Qwen3-30B-A3B-GPTQ-Int4"

# --- 1. Pydantic Model (MODIFIED to include route_type) ---
class RoutePlan(BaseModel):
    """Extracted list of locations and the route type for a route calculation."""
    locations: List[str] = Field(
        description="An ordered list of locations for the route, from start to finish."
    )
    # MODIFIED: Added route_type field
    route_type: str = Field(
        description="The type of route profile, e.g., 'driving', 'walking', 'terrain'. Defaults to 'driving' if not specified.",
        default="driving"
    )

# --- 2. Real External API Tools ---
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

# MODIFIED: get_route_data now accepts and uses a 'profile' parameter
def get_route_data(coords1: dict, coords2: dict, profile: str = "driving") -> dict:
    """
    Calls OSRM API using a specific profile (e.g., 'driving', 'foot', 'bike')
    and returns route details as a dictionary.
    """
    # Simple validation for the public OSRM server
    supported_profiles = ["driving", "foot", "bike"]
    if profile not in supported_profiles:
        print(f"   [Tool Warning] Unsupported profile '{profile}'. Defaulting to 'driving'.")
        profile = "driving"
        
    print(f"   [Tool Called] OSRM API: Calculating route segment using '{profile}' profile...")
    start_time = time.time()
    coords_str = f"{coords1['lon']},{coords1['lat']};{coords2['lon']},{coords2['lat']}"
    # The URL is now dynamic based on the profile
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

# --- 3. Enhanced LLM Call (MODIFIED for the new model) ---
def call_llm_with_requests(prompt: str) -> dict:
    """Calls the LLM to extract an ordered list of locations and the route type."""
    payload = {
        "model": YOUR_MODEL_NAME,
        "messages": [
            {
                "role": "system",
                "content": """You are an expert assistant that extracts location and routing information from user requests.
                Your job is to identify all locations and the type of route requested (e.g., car, walking, terrain).
                Return a JSON object with 'locations' (an ordered list) and 'route_type'.
                The route_type should be a single, simple keyword. Map user terms to profiles: 'car', 'drive' -> 'driving'; 'walk', 'on foot' -> 'foot'; 'bike', 'cycle' -> 'bike'.
                If no specific route type is mentioned, default to 'driving'.
                
                Examples:
                - User: "How to get from Mumbai to Pune?" -> {"locations": ["Mumbai", "Pune"], "route_type": "driving"}
                - User: "Walking directions from Connaught Place to India Gate" -> {"locations": ["Connaught Place", "India Gate"], "route_type": "foot"}
                - User: "Distance from Delhi to Mumbai via layer duct or terrain" -> {"locations": ["Delhi", "Mumbai"], "route_type": "terrain"}
                
                Always respond with a valid JSON object.
                """
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.0,
        "max_tokens": 150,
        "response_format": {"type": "json_object"}
    }
    headers = {"Content-Type": "application/json"}
    try:
        response = requests.post(YOUR_BASE_URL, json=payload, headers=headers, timeout=60)
        response.raise_for_status()
        content = response.json()['choices'][0]['message']['content']
        return json.loads(content)
    except (requests.exceptions.RequestException, json.JSONDecodeError, KeyError) as e:
        print(f"   [LLM Error] Failed to get valid JSON from LLM: {e}")
        return {"locations": [], "route_type": "driving"}

# --- 4. Agent State and Nodes (MODIFIED) ---
class AgentState(TypedDict):
    intent: str
    locations: List[str]
    route_type: str # MODIFIED: Added route_type to the state
    result: str

def orchestrator_agent(state: AgentState) -> AgentState:
    """Uses the LLM to extract the locations and route type from the user's intent."""
    print("\n--- Executing Orchestrator Agent ---")
    extracted_data = call_llm_with_requests(state['intent'])
    
    locations = extracted_data.get('locations', [])
    # MODIFIED: Extract route_type and add it to the state
    route_type = extracted_data.get('route_type', 'driving').lower()
    
    state['locations'] = locations
    state['route_type'] = route_type # Add to state
    
    print(f"LLM Extracted Locations: {locations}")
    print(f"LLM Extracted Route Type: {route_type}")
    
    if len(locations) < 2:
        state['result'] = "I'm sorry, I need at least a starting point and a destination to plan a route."
        
    print("--- Orchestrator Agent Complete ---")
    return state

def path_agent(state: AgentState) -> AgentState:
    """Calculates the full multi-leg journey using the specified route type."""
    print("\n--- Executing Path Agent ---")
    if state.get('result'):
        print("--- Path Agent Skipped due to previous error ---")
        return state

    locations = state['locations']
    # MODIFIED: Get the route_type from the state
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
        start_loc_name = locations[i]
        end_loc_name = locations[i+1]
        print(f"\nCalculating leg {i+1}: from '{start_loc_name}' to '{end_loc_name}'")
        
        # MODIFIED: Pass the route_type to the tool
        segment_data = get_route_data(all_coords[i], all_coords[i+1], profile=route_type)
        
        if segment_data:
            total_distance += segment_data["distance"]
            total_duration += segment_data["duration"]
        else:
            state['result'] = f"Could not calculate the route from {start_loc_name} to {end_loc_name}."
            print("--- Path Agent Failed ---")
            return state

    # MODIFIED: Updated result string to be more descriptive
    waypoints = " via " + ", ".join(locations[1:-1]) if len(locations) > 2 else ""
    # Note: OSRM public server will default 'terrain' to 'driving', so the result reflects that.
    # A real implementation might connect to a different service for a 'terrain' profile.
    final_profile_used = "driving" if route_type not in ["driving", "foot", "bike"] else route_type
    state['result'] = (
        f"✅ The total **{final_profile_used}** distance from {locations[0]} to {locations[-1]}{waypoints} "
        f"is approximately **{total_distance:.2f} km**. \n"
        f"Estimated total travel time is **{total_duration:.0f} minutes**."
    )
    print("--- Path Agent Complete ---")
    return state

# --- 5. Graph Definition and Execution ---
workflow = StateGraph(AgentState)
workflow.add_node("orchestrator", orchestrator_agent)
workflow.add_node("path_agent", path_agent)
workflow.set_entry_point("orchestrator")
workflow.add_edge("orchestrator", "path_agent")
workflow.add_edge("path_agent", END)
app = workflow.compile()

# --- Example Execution ---
print("Please enter your route query (e.g., 'walking directions from Delhi to Jaipur via Agra'):")
user_input = input()
user_intent = {"intent": user_input}

print("\n--- Starting Agent Workflow ---")
start_time = time.time()
final_state = None
for s in app.stream(user_intent):
    final_state = s
end_time = time.time()
total_time = end_time - start_time

print("\n\n===================================")
print("✅ Workflow Complete. Final Result:")
print(final_state['path_agent']['result'])
print(f"Total Time Taken: {total_time:.2f} seconds")
print("===================================\n")