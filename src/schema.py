from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator

class SensorReading(BaseModel):
    sensor_id: str = Field(..., description="Unique identifier for the soil moisture/temperature sensor")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Time of the reading")
    moisture_level: float = Field(..., ge=0.0, le=100.0, description="Soil moisture level as a percentage")
    temperature_celsius: float = Field(..., description="Soil temperature in Celsius")

class FarmSensorData(BaseModel):
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Time of data capture")
    
    # Soil Moisture (Percentage validation between 0 and 100)
    soil_moisture: float = Field(
        ..., 
        ge=0.0, 
        le=100.0, 
        description="Current soil moisture level as a percentage"
    )
    
    # Ambient Temperature
    ambient_temperature: float = Field(
        ..., 
        description="Air temperature surrounding the crop area in Celsius"
    )
    
    # Rainfall Forecast (Text context for the Weather Agent)
    rainfall_forecast: str = Field(
        ..., 
        description="Incoming weather forecast string"
    )
    
    # Soil pH (Acidity/Alkalinity validation between 0 and 14)
    soil_ph: float = Field(
        ...,
        ge=0.0,
        le=14.0,
        description="Current soil acidity or alkalinity level (0.0 - 14.0 scale)"
    )

    @field_validator('rainfall_forecast')
    @classmethod
    def forecast_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError('Rainfall forecast text cannot be empty.')
        return v

class IrrigationZone(BaseModel):
    zone_id: str = Field(..., description="Identifier for the irrigation zone")
    name: str = Field(..., description="Friendly name for the zone")
    status: str = Field("inactive", description="Current status of the zone (active, inactive, maintenance)")
    last_watered: Optional[datetime] = None
    target_moisture: float = Field(50.0, ge=0.0, le=100.0, description="Desired target moisture percentage")

class IrrigationSchedule(BaseModel):
    zone_id: str
    start_time: str = Field(..., description="Daily start time, e.g., '06:00'")
    duration_minutes: int = Field(..., gt=0, description="Duration of watering in minutes")
    days_of_week: List[str] = Field(default_factory=list, description="Days of the week to water, e.g., ['Monday', 'Thursday']")
    is_active: bool = True
