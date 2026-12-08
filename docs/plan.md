The 12-hour guide was divided into short sessions:

1. **Session 1 - scaffold:** Estimate 1 hour; established FastAPI, SQLAlchemy, environment fallback, and project structure. Building this took about 1 hour.
2. **Session 2 - domain model:** Estimate 2 hours; modelled users, companies, deals, history, collaborators, and alert dismissals. It took about 2 hours.
3. **Session 3 - authentication and permissions:** Estimate 2 hours; implemented login, signed bearer tokens, visibility, role checks, and ownership checks. It took about 2.5 hours.
4. **Session 4 - core CRUD and lifecycle:** Estimate 2.5 hours; built company/deal CRUD, stage transitions, reopen, and immutable history. It took about 3 hours.
5. **Session 5 - pipeline features:** Estimate 2 hours; added search/filter/sort/pagination, bulk actions, CSV export, and collaborator management. It took about 2 hours.
6. **Session 6 - reporting and alerts:** Estimate 1.5 hours; added dashboard metrics, weekly wins, and reappearing past-due alerts. It took about 1.5 hours.
7. **Session 7 - browser and deployment:** Estimate 1 hour; built the static frontend, seeded demo data, deployed on Render, and wrote documentation. It took about 2 hours.

The lifecycle model, authorization, and append-only history were built before bulk/dashboard features because later actions reuse those invariants.

The stretch ideas were cut completely: they are outside the ten required goals and would add little value without preserving the core experience. The original deployment plan used PostgreSQL, but the implementation also deliberately retained SQLite fallback for local use. Final work was shipped incrementally through Git commits rather than as one bulk commit.