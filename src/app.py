"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

import hashlib
import hmac
import os
import time
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")

ADMIN_SESSION_COOKIE = "admin_session"
ADMIN_SESSION_TTL = 8 * 60 * 60


class LoginCredentials(BaseModel):
    username: str
    password: str


def _admin_auth_config() -> tuple[str, str, str]:
    username = os.getenv("ADMIN_USERNAME")
    password = os.getenv("ADMIN_PASSWORD")
    session_secret = os.getenv("SESSION_SECRET")

    if not username or not password or not session_secret or len(session_secret) < 32:
        raise HTTPException(
            status_code=503,
            detail="Admin authentication is not configured on the server",
        )

    return username, password, session_secret


def _cookie_is_secure() -> bool:
    return os.getenv("COOKIE_SECURE", "true").lower() in {"1", "true", "yes"}


def _session_signature(expires_at: str, secret: str) -> str:
    return hmac.new(
        secret.encode("utf-8"),
        expires_at.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()


def _is_authenticated(request: Request, secret: str) -> bool:
    token = request.cookies.get(ADMIN_SESSION_COOKIE, "")
    try:
        expires_at, signature = token.split(".", 1)
    except ValueError:
        return False

    if (
        not expires_at.isascii()
        or not expires_at.isdigit()
        or len(expires_at) > 12
        or int(expires_at) <= int(time.time())
    ):
        return False

    expected_signature = _session_signature(expires_at, secret)
    return hmac.compare_digest(signature, expected_signature)


def require_admin(request: Request) -> None:
    _, _, session_secret = _admin_auth_config()
    if not _is_authenticated(request, session_secret):
        raise HTTPException(status_code=401, detail="Teacher sign-in required")


# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

# In-memory activity database
activities = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"]
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"]
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"]
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"]
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"]
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"]
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"]
    }
}


@app.post("/auth/login")
def login(credentials: LoginCredentials, response: Response):
    username, password, session_secret = _admin_auth_config()
    valid_username = hmac.compare_digest(
        credentials.username.encode("utf-8"),
        username.encode("utf-8"),
    )
    valid_password = hmac.compare_digest(
        credentials.password.encode("utf-8"),
        password.encode("utf-8"),
    )
    if not valid_username or not valid_password:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    expires_at = str(int(time.time()) + ADMIN_SESSION_TTL)
    token = f"{expires_at}.{_session_signature(expires_at, session_secret)}"
    response.set_cookie(
        key=ADMIN_SESSION_COOKIE,
        value=token,
        max_age=ADMIN_SESSION_TTL,
        httponly=True,
        secure=_cookie_is_secure(),
        samesite="strict",
        path="/",
    )
    response.headers["Cache-Control"] = "no-store"
    return {"authenticated": True}


@app.post("/auth/logout")
def logout(response: Response):
    response.delete_cookie(
        key=ADMIN_SESSION_COOKIE,
        httponly=True,
        secure=_cookie_is_secure(),
        samesite="strict",
        path="/",
    )
    return {"authenticated": False}


@app.get("/auth/status")
def auth_status(request: Request):
    try:
        _, _, session_secret = _admin_auth_config()
    except HTTPException as error:
        if error.status_code != 503:
            raise
        return {"authenticated": False, "configured": False}

    return {
        "authenticated": _is_authenticated(request, session_secret),
        "configured": True,
    }


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    return activities


@app.post("/activities/{activity_name}/signup", dependencies=[Depends(require_admin)])
def signup_for_activity(activity_name: str, email: str):
    """Sign up a student for an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is not already signed up
    if email in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is already signed up"
        )

    # Add student
    activity["participants"].append(email)
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete(
    "/activities/{activity_name}/unregister",
    dependencies=[Depends(require_admin)],
)
def unregister_from_activity(activity_name: str, email: str):
    """Unregister a student from an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is signed up
    if email not in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity"
        )

    # Remove student
    activity["participants"].remove(email)
    return {"message": f"Unregistered {email} from {activity_name}"}
