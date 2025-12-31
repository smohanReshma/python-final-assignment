from fastapi import FastAPI
from . import models
from .database import engine
from sqlalchemy.orm import Session
from .routers import doctors, patients, authentication

app = FastAPI()

models.Base.metadata.create_all(engine)

app.include_router(authentication.router)
app.include_router(doctors.router)
app.include_router(patients.router)