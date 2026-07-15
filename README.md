# Agentic Workflow Orchestrator

A robust, production-ready Multi-Agent system built with **LangGraph** and **LangChain**. This project uses a locally hosted Large Language Model (Qwen 2.5) to interpret natural language queries, maintain persistent conversational memory, and dynamically route tasks to specialized sub-agents.

## 🌟 Features

- **Conversational Memory**: Utilizes `SQLChatMessageHistory` backed by SQLite to remember past interactions and maintain context across multiple sessions.
- **Dynamic Routing**: An intelligent `Orchestrator Agent` evaluates user queries and routes them to the appropriate specialized agent.
- **Specialized Agents**:
  - 🗺️ **Path Agent**: Calculates driving distances and travel times between locations using Nominatim (OpenStreetMap) and OSRM APIs.
  - 🎵 **Song Agent**: Automatically searches and plays requested songs on YouTube.
  - 📚 **Research Agent**: Directly queries Google Scholar for academic papers and research topics.
  - 🏃 **Wellness Agent**: Calculates BMI/BMR and generates personalized, beginner-friendly workout and diet plans using the API Ninjas Exercise API.
  - ✈️ **Holiday Planner Agent**: Generates comprehensive travel itineraries, fetching Points of Interest (OpenTripMap) and historical weather data (Open-Meteo).
- **Production Structure**: Organized with a modular architecture separating configurations, agent states, external tool logic, and core graph definitions.

## 📁 Project Structure

```text
prod_agent/
├── config/
│   ├── __init__.py
│   └── settings.py          # API keys, DB names, and Model URLs
├── tools/
│   ├── __init__.py
│   ├── decorators.py        # @time_agent and @time_tool monitoring wrappers
│   ├── external_tools.py    # Third-party API integrations (OSRM, OpenTripMap, etc.)
│   └── llm_utils.py         # LLM calling utilities
├── agents/
│   ├── __init__.py
│   ├── state.py             # AgentState TypedDict definition
│   ├── orchestrator.py      # Main intent classifier and dispatcher
│   ├── path_agent.py        # Location/distance calculator
│   ├── song_agent.py        # YouTube tool caller
│   ├── research_agent.py    # Google scholar tool caller
│   ├── wellness_agent.py    # Fitness and diet plan generator
│   └── holiday_planner.py   # Vacation itinerary generator
├── memory/
│   └── __init__.py          
├── graph.py                 # LangGraph state machine and conditional routing logic
├── main.py                  # CLI entry point and conversation loop
└── requirements.txt         # Project dependencies
```

## 🚀 Getting Started

### Prerequisites

Ensure you have Python 3.10+ installed. This project uses `uv` for fast dependency management, but standard `pip` works perfectly as well.

### 1. Installation

Clone the repository and install the required dependencies into your virtual environment:

```bash
# Create and activate a virtual environment (if not already active)
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

Open `config/settings.py` to configure your environment variables and endpoints:

- Update `YOUR_VM_URL` to point to your local LLM inference server (e.g., vLLM or Ollama).
- Update `YOUR_MODEL_NAME` to match the model running on your server.
- Insert your personal API keys for `API_NINJAS_KEY` and `OPENTRIPMAP_API_KEY` if you intend to use the Wellness and Holiday Planner agents.

### 3. Running the Agent

Start the conversational loop by running the main entry point:

```bash
python main.py
```

You will be prompted to enter a Session ID. You can enter an existing ID to resume a previous conversation (loaded from the local SQLite database), or type a new one to start fresh.

## 🛠️ Usage Examples

Once the agent is running, you can try out prompts like:

- **Routing**: *"I want to know the distance between Delhi and Gurgaon."*
- **Wellness**: *"I am a 25 year old male, 175cm tall, weighing 85kg. Can you make me a workout plan?"*
- **Holiday**: *"Plan a 3-day trip to Paris for me next month. I love history and food."*
- **Music**: *"Play the title track from the movie Inception."*
- **Research**: *"Find me some recent papers on multi-agent reinforcement learning."*
