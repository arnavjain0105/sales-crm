`users`: id, email, name, password_hash, role.

`companies`: id, name, industry, website, owner_id, archived, timestamps. One owner to many companies.

`deals`: id, company_id, title, value (exact two-decimal NUMERIC), expected_close_date, close_date_changed_at, owner_id, stage, closed_stage, timestamps. One company to many deals; one user to many owned deals.

`deal_collaborators`: deal_id and user_id composite key. Many-to-many join.

`deal_history`: id, deal_id, event_type, old/new values, reason, actor_id, created_at. Append-only application timeline. No update/delete API.

`alert_dismissals`: id, deal_id, user_id, dismissed_at, dismissed_close_date, unique deal/user pair.

Database constraints enforce uniqueness and foreign keys where the database supports it. Application constraints enforce lifecycle transitions and role visibility. `value` uses NUMERIC rather than floating point. Close-date update timestamps provide alert reactivation after a date changes. The biggest future bottleneck would be unindexed dashboard/history scans and deal text search at 100x data; indexes and server-side reporting queries would be needed.