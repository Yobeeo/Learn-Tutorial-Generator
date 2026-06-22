import os
from dotenv import load_dotenv

load_dotenv()

TUTORIALS_DIR = os.getenv("TUTORIALS_DIR", "./tutorials")
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))
