# PadelCourt

[![Vue.js](https://img.shields.io/badge/Vue.js-3-4FC08D?style=flat-square&logo=vuedotjs&logoColor=white)](https://vuejs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?style=flat-square&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
![Status](https://img.shields.io/badge/Status-In%20Development-orange?style=flat-square)

PadelCourt is a web-based padel venue booking and management system developed for the Web Application Development course.

It provides a platform for customers to discover padel venues, check court availability, and make reservations. Venue managers can manage their venues, courts, pricing, operating hours, and bookings through a dedicated dashboard.

## Features

- **Customer Portal:** Browse venues, search by area, check court availability, make bookings, and view booking history.
- **Manager Dashboard:** Manage venues, courts, pricing, operating hours, bookings, and occupancy.
- **Authentication:** JWT-based authentication with role-based access control.
- **Booking Management:** Transactional booking validation to prevent overlapping reservations.
- **Payment Simulation:** Manage payment statuses without an external payment gateway.

## Tech Stack

| Technology | Purpose |
| --- | --- |
| Vue 3, Vite | Frontend application |
| Vue Router, Pinia | Routing and state management |
| Python, FastAPI | Backend REST API |
| Pydantic | Data validation |
| PostgreSQL | Relational database |
| SQLAlchemy 2.x | Database ORM |
| Alembic | Database migrations |
| JWT, bcrypt | Authentication and password hashing |
| Nginx | Web server and reverse proxy |

## Architecture

PadelCourt follows a client-server architecture:

```text
Customer / Venue Manager
          |
          v
     Vue 3 Frontend
          |
       REST API
          |
          v
      FastAPI
          |
      SQLAlchemy
          |
          v
      PostgreSQL
```

## Project Structure

```text
padelcourt/
├── frontend/
│   ├── public/
│   └── src/
├── backend/
│   ├── app/
│   ├── alembic/
│   └── tests/
├── .env.example
├── .gitignore
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.x
- Node.js and npm
- PostgreSQL
- Git

### Installation

Clone the repository:

```bash
git clone https://github.com/fikriandrrhm19/padelcourt.git
cd padelcourt
cp .env.example .env
```

Configure the required environment variables in `.env`.

**Backend:**

```bash
cd backend

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
alembic upgrade head

uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Frontend** (in a separate terminal):

```bash
cd frontend

npm install
npm run dev
```

## Testing

Run backend tests:

```bash
cd backend
.venv/bin/python -m pytest -q
```

Build the frontend:

```bash
cd frontend
npm run build
```

## Scope & Limitations

- Payment processing is simulated; no real payment gateway is integrated.
- External WhatsApp and SMS notifications are not included.
- Membership, loyalty points, and court reviews are outside the project scope.
- Demo venues and sample data are intended for academic demonstration.
