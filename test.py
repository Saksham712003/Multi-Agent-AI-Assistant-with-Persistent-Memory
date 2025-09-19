import requests
import json

YOUR_BASE_URL = "http://10.10.21.6:8001/v1/chat/completions"
YOUR_MODEL_NAME = "Qwen/Qwen3-30B-A3B-GPTQ-Int4"
# YOUR_BASE_URL = "http://10.10.21.6:11434/v1/chat/completions"
# YOUR_MODEL_NAME = "qwen3:30b"
def check_model_status():
    """
    Checks if the model endpoint is accessible using requests
    """
    print("--- LLM Connection Health Check ---")
    print(f"Attempting to connect to model '{YOUR_MODEL_NAME}' at '{YOUR_BASE_URL}'...")

    try:
        # Prepare the request payload
        payload = {
            "model": YOUR_MODEL_NAME,
            "messages": [
                {
                    "role": "user",
                    "content": input("enter the query:")
                }
            ]
        }

        headers = {
            "Content-Type": "application/json",
           
        }

        # Send the request
        print("Sending test message...")
        response = requests.post(
            YOUR_BASE_URL,
            json=payload,
            headers=headers,
            timeout=30
        )

        # Check response status
        if response.status_code == 200: 
            response_data = response.json()
            
            if 'choices' in response_data and len(response_data['choices']) > 0:
                model_response = response_data['choices'][0]['message']['content'].strip()
                print("\n✅ SUCCESS: The model is running and responded.")
                print(f"   Model Response: '{model_response}'")
            else:
                print("\n❌ FAILURE: Received 200 but no valid response structure")
                print(f"   Response: {response_data}")
                
        else:
            print(f"\n❌ FAILURE: HTTP Status Code: {response.status_code}")
            print(f"   Response: {response.text}")
            print("\n   Troubleshooting Tips:")
            print("   1. Check if the service supports OpenAI-compatible API at this endpoint")
            print("   2. Verify the model name is correct")
            print("   3. Check if the service requires authentication")

    except requests.exceptions.ConnectionError:
        print("\n❌ FAILURE: Could not connect to the endpoint")
        print("   The service may be offline or the URL is incorrect")
        
    except requests.exceptions.Timeout:
        print("\n❌ FAILURE: Request timed out")
        print("   The service may be overloaded or unresponsive")
        
    except requests.exceptions.RequestException as e:
        print(f"\n❌ FAILURE: Request error: {e}")
        
    except Exception as e:
        print(f"\n❌ FAILURE: Unexpected error: {e}")

if __name__ == "__main__":
    check_model_status()