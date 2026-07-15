import datetime
from prod_agent.agents.state import AgentState
from prod_agent.tools.decorators import time_agent
from prod_agent.tools.llm_utils import call_llm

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
