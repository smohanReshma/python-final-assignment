# Doctor Appointment API

A RESTful API built with FastAPI for managing doctor appointments. Features JWT-based authentication and Role-Based Access Control (RBAC) with two user roles: Doctor and Patient.

## Table of Contents

- [Setup Instructions](#setup-instructions)
- [Project Structure](#project-structure)
- [Authentication Flow](#authentication-flow)
- [RBAC Design](#rbac-design)
- [API Endpoints](#api-endpoints)

---

## Setup Instructions

### Prerequisites

- Python 3.10+
- pip (Python package manager)

### Step-by-Step Setup

1. **Clone/Navigate to the project folder**

   ```bash
   cd python-final-assignment
   ```

2. **Create a virtual environment**

   ```bash
   python3 -m venv doc-app-api-env
   ```

3. **Activate the virtual environment**

   ```bash
   source doc-app-api-env/bin/activate
   ```

4. **Install dependencies**

   ```bash
   pip3 install -r requirements.txt
   ```

5. **Run the application**

   ```bash
   uvicorn doctor-appointment-api.main:app --reload
   ```

6. **Access the API**
   - API Base URL: `http://127.0.0.1:8000`
   - Interactive API Documentation (Swagger): `http://127.0.0.1:8000/docs`
   - Alternative API Documentation (ReDoc): `http://127.0.0.1:8000/redoc`

---

## Project Structure

```
python-final-assignment/
├── requirements.txt                 # Project dependencies
├── doc_appointment_service.db       # SQLite database (auto-generated)
├── doc-app-api-env/                 # Virtual environment
└── doctor-appointment-api/          # Main application package
    ├── __init__.py                  # Package initializer
    ├── main.py                      # FastAPI application entry point
    ├── database.py                  # Database configuration & session management
    ├── models.py                    # SQLAlchemy ORM models
    ├── schemas.py                   # Pydantic schemas for validation
    ├── hashing.py                   # Password hashing utilities
    ├── token.py                     # JWT token creation & verification
    ├── oauth2.py                    # OAuth2 authentication dependencies
    ├── routers/                     # API route handlers
    │   ├── __init__.py
    │   ├── authentication.py        # Login endpoint
    │   ├── doctors.py               # Doctor-specific endpoints
    │   └── patients.py              # Patient-specific endpoints
    └── repository/                  # Database operations (optional layer)
        ├── doctors.py
        └── patients.py
```

---

## Authentication Flow

The API uses **JWT (JSON Web Token)** based authentication with **OAuth2 Password Bearer** flow.

### How It Works

```
┌─────────────┐     1. Register      ┌─────────────┐
│   Client    │ ──────────────────▶  │   /register │
│             │                      │  (Doctor or │
│             │                      │   Patient)  │
└─────────────┘                      └─────────────┘
       │
       │ 2. Login (email + password)
       ▼
┌─────────────┐                      ┌─────────────┐
│   Client    │ ──────────────────▶  │   /login    │
│             │                      │             │
│             │ ◀──────────────────  │  Returns    │
│             │    3. JWT Token      │  JWT Token  │
└─────────────┘                      └─────────────┘
       │
       │ 4. Request with Bearer Token
       ▼
┌─────────────┐                      ┌─────────────┐
│   Client    │ ──────────────────▶  │  Protected  │
│             │  Authorization:      │  Endpoints  │
│             │  Bearer <token>      │             │
└─────────────┘                      └─────────────┘
```

### Authentication Components

#### 1. Password Hashing (`hashing.py`)

Passwords are securely hashed using **bcrypt** before storage:

```python
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class Hash():
    def get_hashed_password(password: str):
        return pwd_context.hash(password)

    def verify_password(plain_password: str, hashed_password: str):
        return pwd_context.verify(plain_password, hashed_password)
```

#### 2. JWT Token Creation (`token.py`)

Tokens are created using the **python-jose** library with HS256 algorithm:

- **Secret Key**: Used to sign and verify tokens
- **Algorithm**: HS256 (HMAC with SHA-256)
- **Expiration**: 30 days (configurable)
- **Payload**: Contains user email in the `sub` (subject) claim

```python
def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + expires_delta
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt
```

#### 3. Token Verification (`oauth2.py`)

Protected endpoints use the `get_current_user` dependency to:

1. Extract the Bearer token from the `Authorization` header
2. Decode and verify the JWT token
3. Retrieve the user from the database using the email in the token
4. Return the authenticated user object

```python
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

def get_current_user(
    tokenn: str = Depends(oauth2_scheme),
    db: Session = Depends(database.get_db)
):
    # Verify token and return user
    token_data = token.verify_token(tokenn, credentials_exception)
    user = db.query(models.User).filter(
        models.User.email == token_data.email
    ).first()
    return user
```

### Login Flow

1. User sends `POST /login` with email and password
2. Server verifies credentials against the database
3. If valid, server creates a JWT token with user's email
4. Token is returned to the client
5. Client includes token in subsequent requests: `Authorization: Bearer <token>`

---

## RBAC Design

The API implements **Role-Based Access Control (RBAC)** with two distinct roles:

### User Roles

| Role      | Description                           |
|-----------|---------------------------------------|
| `Doctor`  | Medical professionals offering services |
| `Patient` | Users seeking medical appointments    |

### Role Definition (`models.py`)

```python
class UserRole(enum.Enum):
    Doctor = "Doctor"
    Patient = "Patient"

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, nullable=False)
    password = Column(String, nullable=False)
    name = Column(String, nullable=False)
    role = Column(Enum(UserRole), nullable=False)
```

### Access Control Matrix

| Endpoint                              | Doctor | Patient | Unauthenticated |
|---------------------------------------|:------:|:-------:|:---------------:|
| `POST /doctor/register`               |   -    |    -    |       ✓         |
| `POST /patient/register`              |   -    |    -    |       ✓         |
| `POST /login`                         |   -    |    -    |       ✓         |
| `POST /doctor/availability`           |   ✓    |    ✗    |       ✗         |
| `GET /doctor/appointments`            |   ✓    |    ✗    |       ✗         |
| `GET /patient/doctors`                |   ✓    |    ✓    |       ✗         |
| `GET /patient/doctors/{id}/availability` |   ✓    |    ✓    |       ✗         |
| `POST /patient/appointments`          |   ✗    |    ✓    |       ✗         |
| `DELETE /patient/appointments/{id}`   |   ✗    |    ✓    |       ✗         |

**Legend:** ✓ = Allowed | ✗ = Forbidden (403) | - = Not applicable

### How RBAC is Enforced

Role checks are performed within endpoint handlers using the authenticated user:

```python
@router.post("/availability")
def set_availability(
    request: schemas.AvailabilityCreate,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(get_current_user)  # Auth required
):
    # RBAC Check
    if current_user.role != models.UserRole.Doctor:
        raise HTTPException(status_code=403, detail="Only doctors can set availability")
    
    # ... proceed with operation
```

### Role-Specific Capabilities

#### Doctor Role

| Capability              | Endpoint                    | Description                          |
|------------------------|-----------------------------|------------------------------------|
| Set Availability       | `POST /doctor/availability` | Define available time slots        |
| View Own Appointments  | `GET /doctor/appointments`  | See upcoming patient appointments  |

#### Patient Role

| Capability              | Endpoint                                 | Description                      |
|------------------------|------------------------------------------|----------------------------------|
| List Doctors           | `GET /patient/doctors`                   | Browse available doctors         |
| View Doctor Availability| `GET /patient/doctors/{id}/availability` | Check doctor's available slots   |
| Book Appointment       | `POST /patient/appointments`             | Schedule an appointment          |
| Cancel Appointment     | `DELETE /patient/appointments/{id}`      | Cancel own appointment           |

---

## API Endpoints

### Authentication

| Method | Endpoint             | Description           | Auth Required |
|--------|---------------------|-----------------------|:-------------:|
| POST   | `/doctor/register`  | Register as doctor    | No            |
| POST   | `/patient/register` | Register as patient   | No            |
| POST   | `/login`            | Login & get JWT token | No            |

### Doctor Endpoints

| Method | Endpoint              | Description              | Auth Required | Role Required |
|--------|-----------------------|--------------------------|:-------------:|:-------------:|
| POST   | `/doctor/availability`| Set availability slots   | Yes           | Doctor        |
| GET    | `/doctor/appointments`| View own appointments    | Yes           | Doctor        |

### Patient Endpoints

| Method | Endpoint                                | Description              | Auth Required | Role Required |
|--------|-----------------------------------------|--------------------------|:-------------:|:-------------:|
| GET    | `/patient/doctors`                      | List all doctors         | Yes           | Any           |
| GET    | `/patient/doctors/{doctor_id}/availability` | View doctor availability | Yes           | Any           |
| POST   | `/patient/appointments`                 | Book an appointment      | Yes           | Patient       |
| DELETE | `/patient/appointments/{appointment_id}`| Cancel appointment       | Yes           | Patient       |

---

## Data Models

### User

- `id`: Unique identifier
- `email`: User's email (unique)
- `password`: Bcrypt hashed password
- `name`: User's full name
- `role`: Either "Doctor" or "Patient"

### Availability

- `id`: Unique identifier
- `doctor_id`: Reference to doctor user
- `start_time`: Availability start datetime
- `end_time`: Availability end datetime

### Appointment

- `id`: Unique identifier
- `doctor_id`: Reference to doctor
- `patient_id`: Reference to patient
- `appointment_time`: Scheduled datetime
- `created_at`: Timestamp of booking

---

## Technologies Used

- **FastAPI** - Modern, fast web framework for building APIs
- **SQLAlchemy** - SQL toolkit and ORM
- **SQLite** - Lightweight database
- **Pydantic** - Data validation using Python type annotations
- **python-jose** - JWT token encoding/decoding
- **passlib + bcrypt** - Secure password hashing
- **Uvicorn** - ASGI server for running the application

