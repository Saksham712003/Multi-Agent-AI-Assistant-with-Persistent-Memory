import json
from prod_agent.agents.state import AgentState
from prod_agent.tools.decorators import time_agent
from prod_agent.tools.external_tools import get_exercise_examples
from prod_agent.tools.llm_utils import call_llm

@time_agent
def wellness_agent(state: AgentState) -> AgentState:
    print("\n--- 2d. Executing Wellness Agent ---")
    try:
        height, weight, age, gender = state['height'], state['weight'], state['age'], state['gender']
    except KeyError:
        state['result'] = "Missing personal details for wellness plan."
        return state
    height_m = height / 100
    bmi = round(weight / (height_m ** 2), 1)
    if bmi < 18.5: category = "Underweight"
    elif 18.5 <= bmi < 25: category = "Normal Weight"
    elif 25 <= bmi < 30: category = "Overweight"
    else: category = "Obese"
    if gender.lower() == 'male': bmr = 10 * weight + 6.25 * height - 5 * age + 5
    else: bmr = 10 * weight + 6.25 * height - 5 * age - 161
    calories = round(bmr * 1.375 - 300)
    exercise_type = 'cardio' if category in ['Overweight', 'Obese'] else 'strength'
    exercises = get_exercise_examples(exercise_type)
    system_prompt = f"""You are a wellness coach. Create a comprehensive, beginner-friendly wellness plan.
User Data: Age: {age}, Gender: {gender}, Height: {height}cm, Weight: {weight}kg, BMI: {bmi} ({category}), Calorie Goal: {calories} kcal/day, Suggested Exercises: {json.dumps(exercises)}.
Generate a plan including: 1. A brief BMI analysis. 2. A sample one-day Indian diet plan. 3. A simple 3-day weekly workout schedule. 4. A motivational closing and disclaimer."""
    llm_response = call_llm(system_prompt, state['intent'])
    state['result'] = llm_response
    return state
