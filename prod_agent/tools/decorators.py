import time
from functools import wraps

def time_agent(agent_func):
    """Decorator that measures the execution time of an entire agent node."""
    @wraps(agent_func)
    def wrapper(state: dict) -> dict:
        agent_name = agent_func.__name__
        start_time = time.time()
        result_state = agent_func(state)
        end_time = time.time()
        print(f"   [Latency Monitor] '{agent_name}' took {end_time - start_time:.2f} seconds.")
        return result_state
    return wrapper

def time_tool(tool_func):
    """Decorator that measures the execution time of a single tool or API call."""
    @wraps(tool_func)
    def wrapper(*args, **kwargs):
        tool_name = tool_func.__name__
        start_time = time.time()
        result = tool_func(*args, **kwargs)
        end_time = time.time()
        print(f"   [API Latency] '{tool_name}' call took {end_time - start_time:.2f}s")
        return result
    return wrapper
