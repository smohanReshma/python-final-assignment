from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from .. import schemas, database, models
from ..oauth2 import get_current_user
from ..hashing import Hash

router = APIRouter(
    prefix="/doctor",
    tags=["doctor"]
)

@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=schemas.User)
def register_doctor(
        request: schemas.UserCreate,
        db: Session = Depends(database.get_db)
):
    # check if email already exists
    existing_user = db.query(models.User).filter(
        models.User.email == request.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    new_doctor = models.User(
        email=request.email,
        name=request.name,
        password=Hash.get_hashed_password(request.password),
        role=schemas.UserRole.doctor
    )

    db.add(new_doctor)
    db.commit()
    db.refresh(new_doctor)

    return new_doctor

@router.post("/availability", status_code=status.HTTP_201_CREATED)
def set_availability(
        request: schemas.AvailabilityCreate,
        db: Session = Depends(database.get_db),
        current_user: models.User = Depends(get_current_user)
):
    if current_user.role != models.UserRole.Doctor:
        raise HTTPException(status_code=403, detail="Only doctors can set availability")

    availability = models.Availability(
        doctor_id=current_user.id,
        start_time=request.start_time,
        end_time=request.end_time
    )

    db.add(availability)
    db.commit()
    db.refresh(availability)

    return availability

@router.get("/appointments", response_model=List[schemas.Appointment])
def get_appointments(
        db: Session = Depends(database.get_db),
        current_user: models.User = Depends(get_current_user)
):
    if current_user.role != models.UserRole.Doctor:
        raise HTTPException(status_code=403, detail="Only doctors can view appointments")

    return db.query(models.Appointment).filter(
        models.Appointment.doctor_id == current_user.id,
        models.Appointment.appointment_time >= datetime.utcnow()
    ).all()

