import json
from prod_agent.agents.state import AgentState
from prod_agent.tools.decorators import time_agent
from prod_agent.tools.external_tools import get_coordinates, get_points_of_interest, get_historical_weather
from prod_agent.tools.llm_utils import call_llm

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
