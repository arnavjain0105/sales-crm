The application has a FastAPI API, SQLAlchemy models, and a dependency-free HTML/CSS/JavaScript browser client.

- Browser requests go to `/app` and call the same-origin FastAPI endpoints.
- Authentication uses a signed bearer token; every protected route resolves the current user server-side.
- SQLAlchemy provides PostgreSQL support for production and SQLite fallback for local development.
- Companies, deals, collaborators, immutable history, and dismissals are stored in relational tables.

Representative action: a rep advances a deal. The browser sends `POST /deals/{id}/stage`; the API loads the deal and user, verifies collaborator/owner/manager access, checks the lifecycle transition, writes stage history, commits, and returns the updated deal.

### Running pieces

- `frontend/index.html`, `frontend/styles.css`, and `frontend/app.js` run in the browser.
- `backend/app/main.py` exposes the FastAPI routes and mounts the static frontend at `/app`.
- `backend/app/models.py` contains SQLAlchemy entities and relationships.
- `backend/app/database.py` creates the engine and request database sessions.
- PostgreSQL is the deployed relational database. SQLite is a local-development fallback.
- Render hosts the API and frontend together. GitHub stores the source and deployment configuration.

### Representative request path

A dashboard request starts in the browser as `GET /dashboard`. The FastAPI bearer-header dependency verifies the signed token and loads the user. The endpoint calculates visible companies/deals, open-deal totals, stage and owner counts, monthly wins/losses, and eight weekly win totals, then returns JSON for the browser to render.

### Deliberately omitted

The stretch ideas are not implemented: email integration, proposal documents, territory rules, quarterly forecasting, custom fields, follow-up tasks, lead scoring, duplicate detection, and commissions.