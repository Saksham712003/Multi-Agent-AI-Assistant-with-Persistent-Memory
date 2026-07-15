import os
from dotenv import load_dotenv

load_dotenv()

API_NINJAS_KEY = os.getenv("API_NINJAS_KEY", "")
OPENTRIPMAP_API_KEY = os.getenv("OPENTRIPMAP_API_KEY", "")

YOUR_VM_URL = "http://10.10.21.23:8001/v1"
YOUR_MODEL_NAME = "Qwen/Qwen2.5-7B-Instruct"

DATABASE_FILE_NAME = "my_chats.db"
