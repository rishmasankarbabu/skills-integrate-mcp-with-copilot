# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Teacher sign-in for signing students up and unregistering them

## Getting Started

1. Install the dependencies:

   ```
   pip install fastapi uvicorn
   ```

2. Run the application:

   ```
   python app.py
   ```

3. Configure teacher access before using signup or unregister:

   ```sh
   export ADMIN_USERNAME="teacher"
   export ADMIN_PASSWORD="<a strong password>"
   export SESSION_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
   ```

   `SESSION_SECRET` must be at least 32 characters. Keep these values outside
   source control. The session cookie is Secure by default; set
   `COOKIE_SECURE=false` only for local development over plain HTTP.

4. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| POST   | `/auth/login`                                                     | Sign in with the configured teacher credentials                    |
| POST   | `/auth/logout`                                                    | End the teacher session                                             |
| GET    | `/auth/status`                                                    | Check whether teacher authentication is configured and active      |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up a student (teacher session required)                         |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Unregister a student (teacher session required)                    |

The login endpoint sets a signed, HttpOnly, SameSite=Strict cookie that expires
after eight hours. Activity viewing remains public.

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

All data is stored in memory, which means data will be reset when the server restarts.
