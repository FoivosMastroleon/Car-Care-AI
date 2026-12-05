# CarCare AI

A web app for keeping track of car maintenance. Owners add their vehicles, log services and expenses, and see at a glance what is due soon or overdue. An AI assistant answers questions about their own cars.

![CI](https://github.com/FoivosMastroleon/Car-Care-AI/actions/workflows/ci.yml/badge.svg)

## Features

- **Vehicles:** add cars with make, model, year, fuel type, plate, optional VIN, mileage and a photo.
- **Maintenance rules:** a set of default service intervals (by km and/or months, filtered by fuel type). Owners can add their own rules or override the defaults for each car.
- **Maintenance records:** log every service, with an optional receipt upload.
- **Maintenance status:** each rule is shown as `ok`, `due soon`, `overdue` or `no history`, based on both mileage and date.
- **Expenses:** track costs per car, with a summary. Records that have a cost create a matching expense automatically.
- **Reminders:** created and updated automatically from the maintenance status, and can be dismissed.
- **AI assistant:** a chat backed by Google Gemini that knows the user's vehicles and history. Chats are encrypted in the database, deleted after 180 days of inactivity, and capped by a daily message limit.
- **Admin dashboard:** stats, user and role management, and lists of every vehicle and rule with search and pagination.
- **Setup guide:** new users are guided through their profile and first car after signing up.

## Tech stack

| Part | Technologies |
| --- | --- |
| Backend | Python, FastAPI, SQLAlchemy 2.0, Pydantic v2, SQLite |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS, React Router, React Hook Form + Zod |
| Services | Cloudinary (photo and receipt uploads), Google Gemini (AI assistant) |
| Testing / CI | pytest, GitHub Actions |

## Security

- Short-lived access tokens (15 minutes), kept only in memory on the client.
- Refresh tokens in an `httpOnly`, `SameSite=strict` cookie, stored hashed, rotated on every use, with reuse detection that revokes the whole session.
- Changing your password signs out your other sessions.
- Login rate limiting per email, per IP and per email + IP, with a constant-time password check so that responses don't reveal whether an account exists.
- Chat titles and messages are encrypted at rest (Fernet).

## Project structure

```
Car Care AI/
├── server/                 FastAPI backend
│   ├── src/
│   │   ├── models/         SQLAlchemy tables
│   │   ├── schemas/        Pydantic request/response models (camelCase JSON)
│   │   ├── crud/           Database queries
│   │   ├── services/       Business logic
│   │   ├── routes/         API endpoints
│   │   ├── dependencies/   Auth and pagination dependencies
│   │   └── utils/          JWT, passwords, encryption, Cloudinary, Gemini
│   ├── scripts/            One-off database scripts (seeding, migrations)
│   └── tests/              pytest suite
├── client/                 React frontend
│   └── src/
│       ├── api/            API calls (axios)
│       ├── pages/          Pages, including admin/ and vehicles/
│       ├── components/     Shared UI components
│       └── context/        Auth state
└── .github/workflows/      CI
```

Each request goes **route → service → crud → model**. Routes handle HTTP, services hold the rules (ownership, conflicts, status logic), and crud functions talk to the database.

## Getting started

### Requirements

- Python 3.12+
- Node.js 24+
- Optional: a [Cloudinary](https://cloudinary.com/) account for uploads and a [Gemini API key](https://aistudio.google.com/) for the assistant. The rest of the app works without them.

### 1. Backend

```bash
cd server
python -m venv venv

# Windows (PowerShell)
.\venv\Scripts\Activate.ps1
# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
```

Create `server/.env`:

```env
# Required
JWT_SECRET_KEY=change-me-to-a-long-random-string
CHAT_ENCRYPTION_KEY=

# Optional: photo and receipt uploads
CLOUDINARY_CLOUD_NAME=
CLOUDINARY_API_KEY=
CLOUDINARY_API_SECRET=

# Optional: AI assistant
GEMINI_API_KEY=
```

Generate the two secrets with:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"                                  # JWT_SECRET_KEY
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"      # CHAT_ENCRYPTION_KEY
```

> Keep a copy of `CHAT_ENCRYPTION_KEY` somewhere safe. If you lose it, the stored chats can't be read again.

Other settings (token lifetimes, rate limits, Gemini model, daily AI limit, chat retention, `FRONTEND_URL`) have defaults in [server/src/config.py](server/src/config.py) and can be overridden in `.env`.

Start the API:

```bash
uvicorn src.main:app --reload
```

The API runs at `http://localhost:8000`, and the interactive docs are at `http://localhost:8000/docs`. The SQLite database (`carcare.db`) and its tables are created on first start.

Load the default maintenance rules (run once, after the server has started at least once):

```bash
python scripts/seed_default_rules.py
```

### 2. Frontend

```bash
cd client
npm install
```

Create `client/.env`:

```env
VITE_API_URL=http://localhost:8000/api
```

Start the dev server:

```bash
npm run dev
```

Open `http://localhost:5173`.

### Making an admin

New accounts are owners. To promote one to admin, change its role in the database:

```bash
sqlite3 server/carcare.db "UPDATE users SET role = 'admin' WHERE email = 'you@example.com';"
```

If the `sqlite3` command isn't installed, open `server/carcare.db` in a GUI tool such as [DB Browser for SQLite](https://sqlitebrowser.org/) and run the same SQL there.

After that, admins can change other users' roles from the admin dashboard.

## Tests

```bash
cd server
pytest
```

The tests use an in-memory SQLite database and a mocked Gemini client, so they don't touch `carcare.db` and need no Cloudinary or Gemini keys. They still need `JWT_SECRET_KEY` and `CHAT_ENCRYPTION_KEY`, either from `server/.env` or as environment variables. CI runs the backend tests and the frontend type check and build on every push to `main` and on every pull request.

## Roadmap

- Mechanic role
- Streaming replies in the AI assistant
- Password reset by email
- Production setup: PostgreSQL with Alembic migrations, security headers, deployment

## License

No license has been chosen yet. Until a `LICENSE` file is added, the code may be viewed but not reused without the author's permission.
