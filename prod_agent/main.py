import os
import sys

# Ensure prod_agent is in the Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from langchain.chains import ConversationChain
from langchain.memory import ConversationBufferMemory
from langchain_community.chat_message_histories import SQLChatMessageHistory

from prod_agent.config.settings import DATABASE_FILE_NAME
from prod_agent.tools.llm_utils import get_llm_for_memory
from prod_agent.graph import build_graph

def main():
    """Sets up the conversational loop, memory, and database connection."""
    app = build_graph()
    llm_for_memory = get_llm_for_memory()
    
    session_id = input("Please enter a Session ID to load or start a new chat: ")
    print("--------------------------------------------------")
    
    # Store database in current directory or specific path
    db_path = f"sqlite:///{DATABASE_FILE_NAME}"
    history = SQLChatMessageHistory(
        session_id=session_id, connection_string=db_path
    )
    
    memory = ConversationBufferMemory(chat_memory=history)
    conversation = ConversationChain(llm=llm_for_memory, memory=memory, verbose=False)
    
    print(f"✅ Multi-Agent System Initialized. Session '{session_id}' is active.")
    print("What can I help you with today? (Type 'exit' or 'quit' to end)")
    
    while True:
        user_input = input("\nEnter your Query: ")
        if user_input.lower() in ["quit", "exit"]:
            print("Goodbye!")
            break

        print("\n🧠 Thinking with memory...")
        standalone_query = conversation.predict(input=user_input)
        print(f"   Standalone Query for Agent: \"{standalone_query}\"")
        
        initial_state = {"intent": standalone_query}
        
        print("\n===================================")
        print("   Starting Agent Workflow...")
        print("===================================")
        
        final_result_state = {}
        try:
            for s in app.stream(initial_state, {"recursion_limit": 10}):
                last_executed_node = list(s.keys())[0]
                print(f"\n---  Node Executed: '{last_executed_node}' ---")
                final_result_state = s[last_executed_node]
        except Exception as e:
            print(f"\nAn error occurred during workflow execution: {e}")
            final_result_state = {"result": "Workflow failed due to an unexpected error."}

        result = final_result_state.get('result', 'No result found.')
        
        print("\n===================================")
        print("   Workflow Complete!")
        print("\n--- Final Result ---")
        print(result)
        print("===================================")

        memory.save_context({"input": user_input}, {"output": result})

if __name__ == "__main__":
    main()
