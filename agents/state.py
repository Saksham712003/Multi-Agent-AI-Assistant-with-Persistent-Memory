from typing import TypedDict, List, Optional

class AgentState(TypedDict):
    intent: str
    intent_type: str
    locations: List[str]
    song_name: str
    movie_name: str
    topic: str
    height: int
    weight: int
    age: int
    gender: str
    destination: str
    duration_days: Optional[int]
    interests: Optional[List[str]]
    month: str
    result: str
