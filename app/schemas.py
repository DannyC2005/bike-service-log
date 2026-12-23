from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]


class BikeIn(BaseModel):
    name: Name


class Bike(BikeIn):
    id: int


class PartIn(BaseModel):
    name: Name
    installed_on: date
    service_hours: int = Field(gt=0, le=10_000)


class Part(PartIn):
    id: int
    bike_id: int


class ServiceIn(BaseModel):
    serviced_on: date


class PartStatus(BaseModel):
    part_id: int
    part: str
    bike: str
    hours_since_service: float
    service_hours: int
    status: Literal["ok", "soon", "due"]


class ImportResult(BaseModel):
    added: int
    already_there: int


class Ride(BaseModel):
    ride_id: str
    bike_id: int
    ridden_on: date
    minutes: int


class MonthHours(BaseModel):
    month: str
    hours: float
