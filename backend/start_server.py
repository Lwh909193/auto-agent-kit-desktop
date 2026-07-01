"""Start Lynx AI backend server"""
import uvicorn

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=8456, reload=False)
