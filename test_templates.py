# test_templates.py
from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
import uvicorn
import os

app = FastAPI()

# Check if directories exist
print(f"Current directory: {os.getcwd()}")
print(f"templates directory exists: {os.path.exists('templates')}")
print(f"static directory exists: {os.path.exists('static')}")

if os.path.exists('templates'):
    print(f"Files in templates: {os.listdir('templates')}")

# Try to initialize templates
try:
    templates = Jinja2Templates(directory="templates")
    print("✅ Jinja2Templates initialized successfully")
except Exception as e:
    print(f"❌ Error initializing templates: {e}")

@app.get("/test", response_class=HTMLResponse)
async def test(request: Request):
    try:
        return templates.TemplateResponse("main.html", {"request": request})
    except Exception as e:
        return HTMLResponse(content=f"<h1>Error: {str(e)}</h1>")

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8001)