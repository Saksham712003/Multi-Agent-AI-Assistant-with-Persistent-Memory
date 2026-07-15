from langgraph.graph import StateGraph, END
from prod_agent.agents.state import AgentState
from prod_agent.agents.orchestrator import orchestrator_agent
from prod_agent.agents.path_agent import path_agent
from prod_agent.agents.song_agent import song_agent
from prod_agent.agents.research_agent import research_agent
from prod_agent.agents.wellness_agent import wellness_agent
from prod_agent.agents.holiday_planner import holiday_planner_agent

def route_logic(state: AgentState) -> str:
    print(f"\n--- Routing Logic --- (Decision: '{state.get('intent_type')}')")
    return {
        "route": "path_agent", 
        "song": "song_agent", 
        "research": "research_agent",
        "wellness_plan": "wellness_agent", 
        "holiday_plan": "holiday_planner_agent"
    }.get(state.get('intent_type'), END)

def build_graph():
    workflow = StateGraph(AgentState)
    workflow.add_node("orchestrator", orchestrator_agent)
    workflow.add_node("path_agent", path_agent)
    workflow.add_node("song_agent", song_agent)
    workflow.add_node("research_agent", research_agent)
    workflow.add_node("wellness_agent", wellness_agent)
    workflow.add_node("holiday_planner_agent", holiday_planner_agent)
    
    workflow.set_entry_point("orchestrator")
    
    workflow.add_conditional_edges("orchestrator", route_logic, {
        "path_agent": "path_agent", 
        "song_agent": "song_agent", 
        "research_agent": "research_agent",
        "wellness_agent": "wellness_agent", 
        "holiday_planner_agent": "holiday_planner_agent", 
        END: END
    })
    
    workflow.add_edge("path_agent", END)
    workflow.add_edge("song_agent", END)
    workflow.add_edge("research_agent", END)
    workflow.add_edge("wellness_agent", END)
    workflow.add_edge("holiday_planner_agent", END)
    
    return workflow.compile()
