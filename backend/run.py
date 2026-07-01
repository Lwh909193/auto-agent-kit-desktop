"""Run the FastAPI backend server."""
import sys
import os
import subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Ensure AutoAgentKit is installed
try:
    import auto_agent_kit
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", 
                          os.path.join(os.path.dirname(os.path.abspath(__file__)), "requirements.txt")])

import uvicorn

if __name__ == "__main__":
    port = int(os.environ.get("BACKEND_PORT", "8456"))
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=port,
        reload=True,
        log_level="info"
    )
