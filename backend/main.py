# backend/main.py
import os
from typing import Optional

from fastapi import FastAPI, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from .react_agent import run_react_loop, _last_location, _reverse_geocode

load_dotenv()
PORT = int(os.getenv("PORT", "8000"))

app = FastAPI(title="ReAct Weather Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class LocationIn(BaseModel):
    lat: float = Field(..., description="Latitude from browser Geolocation API")
    lon: float = Field(..., description="Longitude from browser Geolocation API")
    city: Optional[str] = None
    region: Optional[str] = None
    country: Optional[str] = None

class AskIn(BaseModel):
    question: str = Field(..., description="User question to the agent")

@app.get("/")
def read_root():
    return {"message": "ReAct Weather Agent API. Use POST /set-location and POST /ask"}

@app.get("/health")
def health_check():
    return {"status": "ok", "location_set": _last_location.get("lat") is not None}

@app.post("/set-location")
def set_location(loc: LocationIn):
    # Store the location and try to reverse geocode if city not provided
    loc_dict = loc.model_dump()
    if not loc_dict.get("city"):
        place_info = _reverse_geocode(loc.lat, loc.lon)
        loc_dict.update(place_info)
    _last_location.update(loc_dict)
    return {"ok": True, "location": _last_location}

@app.post("/ask")
def ask(payload: AskIn):
    result = run_react_loop(payload.question)
    return result
