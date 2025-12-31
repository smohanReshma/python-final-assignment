from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, status, Response, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from .. import schemas, database, token, models
from ..hashing import Hash


router = APIRouter(
    tags=['authentication']
)

@router.post('/login', status_code=status.HTTP_200_OK)
def login(request: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(database.get_db)):
    u = db.query(models.User).filter(
        models.User.email == request.username
    ).first()
    if not Hash.verify_password(request.password, u.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    access_token = token.create_access_token(data={"sub": u.email}, expires_delta=timedelta(days=30))
    return schemas.Token(access_token=access_token, token_type="bearer")
