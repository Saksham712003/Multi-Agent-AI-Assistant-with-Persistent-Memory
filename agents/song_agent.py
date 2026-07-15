from agents.state import AgentState
from tools.decorators import time_agent
from tools.external_tools import play_song_on_youtube

@time_agent
def song_agent(state: AgentState) -> AgentState:
    print("\n--- 2b. Executing Song Agent ---")
    state['result'] = play_song_on_youtube(state.get('song_name', ''), state.get('movie_name', ''))
    return state
