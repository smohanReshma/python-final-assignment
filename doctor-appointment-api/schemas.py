from pydantic import BaseModel, EmailStr
from typing import List
from datetime import datetime
from enum import Enum

class UserRole(str, Enum):
    doctor = "Doctor"
    patient = "Patient"

class UserBase(BaseModel):
    email: EmailStr
    name: str
    role: UserRole

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: int

    class Config:
        from_attributes = True

class AvailabilityBase(BaseModel):
    start_time: datetime
    end_time: datetime

class AvailabilityCreate(AvailabilityBase):
    doctor_id: int

class Availability(AvailabilityBase):
    id: int
    doctor_id: int

    class Config:
        from_attributes = True

class AppointmentBase(BaseModel):
    appointment_time: datetime

class AppointmentCreate(AppointmentBase):
    doctor_id: int
    patient_id: int

class Appointment(AppointmentBase):
    id: int
    doctor_id: int
    patient_id: int
    created_at: datetime

    class Config:
        from_attributes = True

class Login(BaseModel):
    email: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: str | None = None