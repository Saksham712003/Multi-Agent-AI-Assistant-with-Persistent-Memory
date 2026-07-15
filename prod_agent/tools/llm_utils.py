import requests
import json
import re
from langchain_openai import ChatOpenAI
from prod_agent.config.settings import YOUR_VM_URL, YOUR_MODEL_NAME
from prod_agent.tools.decorators import time_tool

def get_llm_for_memory():
    """Creates a LangChain-compatible LLM object for the conversation memory."""
    return ChatOpenAI(
        model=YOUR_MODEL_NAME,
        openai_api_base=YOUR_VM_URL,
        openai_api_key="local-key-is-not-used",
        temperature=0.7,
        max_tokens=7000
    )

@time_tool
def call_llm(system_prompt: str, user_prompt: str, is_json: bool = False) -> str or dict:
    print("   [LLM Called] Processing request...")
    payload = {
        "model": YOUR_MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.2 if is_json else 0.7
    }
    if is_json:
        payload["response_format"] = {"type": "json_object"}
    
    headers = {"Content-Type": "application/json"}
    
    try:
        full_url = f"{YOUR_VM_URL}/chat/completions"
        response = requests.post(full_url, json=payload, headers=headers, timeout=90)
        response.raise_for_status()
        content = response.json()['choices'][0]['message']['content']
        if is_json:
            content = re.sub(r'```json\n|\n```', '', content).strip()
            return json.loads(content)
        return content
    except (requests.exceptions.RequestException, json.JSONDecodeError, KeyError) as e:
        print(f"   [LLM Error] LLM call failed: {e}")
        return {"intent_type": "error", "details": {"reason": "LLM call failed."}} if is_json else "Sorry, I could not process the request."
