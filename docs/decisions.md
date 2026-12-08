1. **FastAPI + SQLAlchemy:** Selected for a clear Python API and portable relational model.
2. **SQLite fallback:** Rejected depending on a local PostgreSQL service for first-run use; PostgreSQL remains supported through `DATABASE_URL`.
3. **One-page vanilla frontend:** Rejected framework setup overhead while preserving server-driven filtering and a usable interface.
4. **Append-only history:** Deal history has no edit/delete route, even for managers.
5. **Numeric/Decimal value:** Rejected float storage to keep exact currency amounts.
6. **Server authorisation:** Rejected UI-only role hiding and put owner/collaborator/manager checks in endpoint logic.
7. **Custom signed token:** Reversed an initial dependency-free assumption after ensuring token expiration and HMAC verification in the API.