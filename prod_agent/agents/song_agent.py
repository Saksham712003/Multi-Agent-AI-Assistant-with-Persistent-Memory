from prod_agent.agents.state import AgentState
from prod_agent.tools.decorators import time_agent
from prod_agent.tools.external_tools import play_song_on_youtube

@time_agent
def song_agent(state: AgentState) -> AgentState:
    print("\n--- 2b. Executing Song Agent ---")
    state['result'] = play_song_on_youtube(state.get('song_name', ''), state.get('movie_name', ''))
    return state
