The application has a FastAPI API, SQLAlchemy models, and a dependency-free HTML/CSS/JavaScript browser client.

- Browser requests go to `/app` and call the same-origin FastAPI endpoints.
- Authentication uses a signed bearer token; every protected route resolves the current user server-side.
- SQLAlchemy provides PostgreSQL support for production and SQLite fallback for local development.
- Companies, deals, collaborators, immutable history, and dismissals are stored in relational tables.

Representative action: a rep advances a deal. The browser sends `POST /deals/{id}/stage`; the API loads the deal and user, verifies collaborator/owner/manager access, checks the lifecycle transition, writes stage history, commits, and returns the updated deal.

Not built: stretch integrations, proposal generation, territory rules, forecasting, custom fields, tasks, lead scoring, duplicate detection, and commission calculation.