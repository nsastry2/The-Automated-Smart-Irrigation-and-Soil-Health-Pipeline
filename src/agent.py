import os
import requests
from google import genai
from google.genai import types

# Initialize the Gemini Client using Vertex AI (GCP ADC authentication)
client = genai.Client(vertexai=True)

MCP_SERVER_URL = "http://127.0.0.1:8000"

def fetch_soil_metrics() -> dict:
    """Fetches real-time sensor data from our local MCP server resource."""
    try:
        response = requests.get(f"{MCP_SERVER_URL}/mcp_server/resources/sensor-data")
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        print(f"❌ Error connecting to MCP Server Resource: {e}")
        return {}

def trigger_irrigation_valve(duration: int) -> dict:
    """Executes the MCP Server Tool to turn on the physical irrigation hardware."""
    try:
        payload = {"duration_minutes": duration}
        response = requests.post(f"{MCP_SERVER_URL}/mcp/tools/trigger-irrigation", json=payload)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        print(f"❌ Error executing MCP Irrigation Tool: {e}")
        return {}

def run_smart_irrigation_pipeline():
    print("🌾 Starting Smart Irrigation and Soil Health Pipeline Agent...\n")
    
    # 1. Read from our MCP Resource
    sensor_data = fetch_soil_metrics()
    if not sensor_data:
        print("❌ Pipeline aborted: Unable to fetch soil context.")
        return
        
    current_moisture = sensor_data.get("soil_moisture", 0.0)
    current_temp = sensor_data.get("ambient_temperature", 0.0)
    forecast_text = sensor_data.get("rainfall_forecast", "")
    current_ph = sensor_data.get("soil_ph", 7.0)
    
    print(f"📊 --- LIVE SENSOR TELEMETRY ---")
    print(f"💧 Soil Moisture: {current_moisture}%")
    print(f"🌡️ Temperature:   {current_temp}°C")
    print(f"☁️ Weather Feed:  \"{forecast_text}\"")
    print(f"🧪 Soil pH:       {current_ph}")
    print(f"--------------------------------")

    # --- 🛑 GUARDRAIL 1: CRITICAL HARDWARE SAFETY GATE (Soggy/Wet Soil Protection) ---
    if current_moisture >= 50.0:
        print(f"\n🛑 CRITICAL SAFETY TRIP: Soil moisture is at {current_moisture}% (Oversaturated/Soggy).")
        print("Action: Automatically blocking all valve activations to protect root health and prevent rot.")
        return  # Bypasses the LLM entirely to protect the farm.

    # --- ⚠️ GUARDRAIL 2: FALSE WEATHER FORECAST OVERRIDE ---
    is_rain_forecasted = any(word in forecast_text.lower() for word in ["rain", "drizzle", "storm"])
    forecast_override_active = False

    if is_rain_forecasted and current_moisture < 25.0:
        forecast_override_active = True
        print(f"\n⚠️ FORECAST OVERRIDE ACTIVATED!")
        print(f"The system detected a conflict: Rain is predicted, but live soil moisture is critically low ({current_moisture}%).")
        print("Reasoning: Assuming a 'false alarm' weather pattern. Prioritizing physical soil health over predictive data.")

    # 2. Construct the intelligent prompt context
    override_context = (
        "CRITICAL NOTICE: A rain forecast is present, but the physical moisture sensor indicates the ground is critically dry. "
        "The forecast is likely a false alarm. You are ordered to OVERRIDE the weather forecast rules and authorize immediate watering."
        if forecast_override_active else ""
    )

    # --- 🧪 HOLISTIC SOIL HEALTH & LEACHING DIAGNOSTICS ---
    current_ph = sensor_data.get("soil_ph", 7.0)
    
    # Contextual check: Is it raining heavily while the soil is already acidic?
    leaching_risk = "HIGH" if (is_rain_forecasted and current_ph < 6.0) else "LOW"
    
    prompt = f"""
    You are an expert Automated Smart Irrigation and Soil Health Agent.
    Analyze the following live sensor data payload and decide if irrigation or soil treatment alert is required:
    
    DATA:
    - Moisture: {current_moisture}%
    - Temperature: {current_temp}C
    - Forecast: "{forecast_text}"
    - Current Soil pH: {current_ph}
    - Calculated Leaching Risk: {leaching_risk}
    
    {override_context}

    Decision Rules:
    1. IRRIGATION:
       - If moisture is below 30%, irrigation is CRITICAL (Recommend 15 mins).
       - If moisture is 30%-50% and Temp > 25C, recommend 5 minutes.
       - If moisture is above 50%, DO NOT WATER under any circumstances.
    
    2. SOIL HEALTH & pH (Leaching Management):
       - Ideal pH range is 6.0 to 7.0.
       - If Soil pH < 6.0 and Leaching Risk is HIGH: Flag a "CRITICAL ACUP (Acidic Concentration Update)" alert. Explain that heavy rainfall is leaching basic nutrients (Calcium, Magnesium) out of the topsoil. Recommend adding agricultural lime once the ground dries.
       - If Soil pH > 7.5: Flag an "ALKALINE ALERT". Recommend adding sulfur.
    
    Respond STRICTLY using this exact blueprint format:
    DECISION: [YES/NO]
    DURATION: [Minutes as an integer, 0 if NO]
    REASONING: [Brief 1-sentence agronomic explanation regarding watering]
    SOIL_DIAGNOSTIC: [Provide a detailed health status report regarding pH and leaching risk here]
    """
    
    # 3. Request LLM Analysis
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt
    )
    
    analysis = response.text
    print("\n🤖 AI Agent Reasoning & Diagnostics:")
    print(analysis)
    
    # 4. Parse decision and dynamically actuate hardware via MCP
    if "DECISION: YES" in analysis:
        try:
            duration_line = [line for line in analysis.split('\n') if "DURATION:" in line][0]
            minutes = int(duration_line.split(":")[1].strip())
            
            print(f"\n🚀 Executing Agent Command: Triggering MCP valve for {minutes} minutes...")
            tool_result = trigger_irrigation_valve(minutes)
            print(f"✅ Server Response: {tool_result}")
        except Exception as parse_error:
            print(f"⚠️ Failed to parse agent parameters: {parse_error}")
    else:
        print("\n☀️ System Status: Standby. Soil moisture is optimal for current conditions.")

if __name__ == "__main__":
    run_smart_irrigation_pipeline()
