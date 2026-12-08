
# Sales CRM

A role-based Sales Customer Relationship Management application.

## Technology Stack

- Frontend: React.js
- Backend: Python FastAPI
- Database: PostgreSQL
- ORM: SQLAlchemy
- Authentication: JWT

## Features

- Role-based authentication
- Company management
- Deal management
- Deal lifecycle tracking
- Sales pipeline analytics
- Activity history
- Past-due alerts

## Run locally

```powershell
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/app/` for the browser application and
`http://127.0.0.1:8000/docs` for the API documentation.

Demo credentials:

- Manager: `manager@salescrm.local` / `manager123`
- Rep: `rep@salescrm.local` / `rep123`
