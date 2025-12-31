from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from .. import schemas, database, models
from ..oauth2 import get_current_user
from ..hashing import Hash

router = APIRouter(
    prefix="/patient",
    tags=["patient"]
)

@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=schemas.User)
def register_patient(
        request: schemas.UserCreate,
        db: Session = Depends(database.get_db)
):
    existing_user = db.query(models.User).filter(
        models.User.email == request.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    new_patient = models.User(
        email=request.email,
        name=request.name,
        password=Hash.get_hashed_password(request.password),
        role=schemas.UserRole.patient
    )

    db.add(new_patient)
    db.commit()
    db.refresh(new_patient)

    return new_patient

@router.get("/doctors", response_model=List[schemas.UserBase])
def list_doctors(
        db: Session = Depends(database.get_db),
        current_user: models.User = Depends(get_current_user)
):
    return db.query(models.User).filter(
        models.User.role == models.UserRole.Doctor
    ).all()

@router.get("/doctors/{doctor_id}/availability", response_model=List[schemas.Availability])
def view_availability(
        doctor_id: int,
        db: Session = Depends(database.get_db),
        current_user: models.User = Depends(get_current_user)
):
    return db.query(models.Availability).filter(
        models.Availability.doctor_id == doctor_id,
        models.Availability.start_time >= datetime.utcnow()
    ).all()

@router.post("/appointments", status_code=status.HTTP_201_CREATED)
def book_appointment(
        request: schemas.AppointmentCreate,
        db: Session = Depends(database.get_db),
        current_user: models.User = Depends(get_current_user)
):
    if current_user.role != models.UserRole.Patient:
        raise HTTPException(status_code=403, detail="Only patients can book appointments")

    existing = db.query(models.Appointment).filter(
        models.Appointment.doctor_id == request.doctor_id,
        models.Appointment.appointment_time == request.appointment_time
    ).first()

    if existing:
        raise HTTPException(status_code=400, detail="Slot already booked")

    appointment = models.Appointment(
        doctor_id=request.doctor_id,
        patient_id=current_user.id,
        appointment_time=request.appointment_time
    )

    db.add(appointment)
    db.commit()
    db.refresh(appointment)

    return appointment

@router.delete("/appointments/{appointment_id}", status_code=status.HTTP_204_NO_CONTENT)
def cancel_appointment(
        appointment_id: int,
        db: Session = Depends(database.get_db),
        current_user: models.User = Depends(get_current_user)
):
    appointment = db.query(models.Appointment).filter(
        models.Appointment.id == appointment_id,
        models.Appointment.patient_id == current_user.id
    ).first()

    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")

    db.delete(appointment)
    db.commit()

