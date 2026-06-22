import random
from datetime import datetime
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from src.schema import FarmSensorData

app = FastAPI(
    title="Smart Irrigation MCP Server",
    description="MCP Server exposing real-time soil health metrics and irrigation controls."
)

# Mock database tracking the current live state of the irrigation valve
irrigation_system_state = {
    "valve_open": False,
    "last_triggered": None,
    "water_duration_minutes": 0
}

@app.get("/")
def home():
    return {"status": "MCP Server is running! Try going to /mcp_server/resources/sensor-data"}

# --- MCP RESOURCE SIMULATION ---
@app.get("/mcp_server/resources/sensor-data", response_model=FarmSensorData)
def get_sensor_data():
    mock_moisture = round(random.uniform(15.0, 55.0), 2)
    mock_temp = round(random.uniform(22.0, 31.0), 1)
    
    forecasts = [
        "Sunny and clear all day.",
        "Scattered clouds, 10% chance of rain.",
        "Heavy rain expected in 3 hours.",
        "Partly cloudy with mild conditions."
    ]
    mock_forecast = random.choice(forecasts)
    
    # Dynamic Simulation: If heavy rain is incoming, simulate a leached, acidic soil drop!
    if "Heavy rain" in mock_forecast:
        mock_ph = round(random.uniform(5.2, 5.9), 2) # Acidic leaching simulation
    else:
        mock_ph = round(random.uniform(6.0, 7.2), 2) # Normal optimal soil
        
    return FarmSensorData(
        timestamp=datetime.utcnow(),
        soil_moisture=mock_moisture,
        ambient_temperature=mock_temp,
        rainfall_forecast=mock_forecast,
        soil_ph=mock_ph
    )


# --- MCP TOOL SIMULATION ---
class TriggerValveInput(BaseModel):
    duration_minutes: int

@app.post("/mcp/tools/trigger-irrigation")
def trigger_irrigation(payload: TriggerValveInput):
    """
    MCP Tool: An executable action the LLM can call.
    Dynamically opens the water valve based on agent decision-making.
    """
    if payload.duration_minutes <= 0 or payload.duration_minutes > 60:
        raise HTTPException(status_code=400, detail="Duration must be between 1 and 60 minutes.")
    
    irrigation_system_state["valve_open"] = True
    irrigation_system_state["last_triggered"] = datetime.utcnow().isoformat()
    irrigation_system_state["water_duration_minutes"] = payload.duration_minutes
    
    return {
        "status": "success",
        "message": f"Irrigation valve opened for {payload.duration_minutes} minutes.",
        "system_state": irrigation_system_state
    }

@app.get("/mcp/status")
def get_system_status():
    """Helper endpoint to check the live state of your farm hardware."""
    return irrigation_system_state
