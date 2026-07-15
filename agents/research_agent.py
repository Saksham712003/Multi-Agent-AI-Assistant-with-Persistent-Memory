from agents.state import AgentState
from tools.decorators import time_agent
from tools.external_tools import search_google_scholar

@time_agent
def research_agent(state: AgentState) -> AgentState:
    print("\n--- 2c. Executing Research Agent ---")
    state['result'] = search_google_scholar(state.get('topic', ''))
    return state
