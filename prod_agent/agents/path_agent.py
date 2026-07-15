from prod_agent.agents.state import AgentState
from prod_agent.tools.decorators import time_agent
from prod_agent.tools.external_tools import get_coordinates, get_route_data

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
