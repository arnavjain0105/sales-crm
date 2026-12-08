### Users

`users`: `id` VARCHAR(36) primary key; `email` VARCHAR(255) unique, indexed; `name` VARCHAR(255); `password_hash` VARCHAR(255); `role` VARCHAR(20). The database stores `manager` or `rep` values, while role visibility is enforced again in API code.

### Companies

`companies`: `id` VARCHAR(36) primary key; `name` VARCHAR(255); `industry` VARCHAR(255); `website` VARCHAR(500) nullable; `owner_id` VARCHAR(36) foreign key to `users.id`; `archived` Boolean; `created_at` and `updated_at` DateTimes. A user owns one or many companies.

### Deals

`deals`: `id` VARCHAR(36) primary key; `company_id` VARCHAR(36) foreign key to `companies.id`; `title` VARCHAR(255); `value` NUMERIC(12,2); `expected_close_date` Date; `close_date_changed_at` DateTime; `owner_id` VARCHAR(36) foreign key to `users.id`; `stage` VARCHAR(20); `closed_stage` VARCHAR(20) nullable; `created_at` and `updated_at` DateTimes. A company owns one or many deals; a user owns one or many deals.

NUMERIC(12,2) prevents binary floating-point currency errors. The database stores `close_date_changed_at` so a dismissed alert can reactivate after a close date is changed.

### Deal collaborators

`deal_collaborators` is a many-to-many join table: `deal_id` and `user_id`, both VARCHAR(36), composite primary key, foreign keys to `deals.id` and `users.id`, and cascade deletion. It permits a user to collaborate on several deals and a deal to have several collaborators.

### Deal history

`deal_history`: `id` VARCHAR(36) primary key; `deal_id` VARCHAR(36) foreign key; `event_type` VARCHAR(30); `old_value` VARCHAR(255) nullable; `new_value` VARCHAR(255) nullable; `reason` Text nullable; `actor_id` VARCHAR(36) foreign key; `created_at` DateTime. This is append-only from the application: there are no edit or delete endpoints.

### Alert dismissals

`alert_dismissals`: `id` VARCHAR(36) primary key; `deal_id` and `user_id` foreign keys; `dismissed_at` DateTime; `dismissed_close_date` Date. A unique constraint prevents duplicate dismissal for one user/deal pair. The alert logic compares this record with the close-date change timestamp.

### Constraints and trade-offs

Unique email and collaborator composite key, primary keys, foreign keys, and required/nullable column types are database constraints. Lifecycle direction, single-stage backward moves, reasons, owner/collaborator permissions, and visibility are application constraints because they depend on user context and state transitions.

The schema is deliberately normalized. No separate weighted-value or dashboard column is stored; reports calculate weighted value from exact deal value and fixed stage probability. This avoids stale derived totals.

At roughly 100 times the current data, the first breakpoints would be unindexed deal text search, full dashboard aggregation, and history scans for large deals. The response would add targeted indexes on company/deal titles, stages, owner IDs, close dates, update timestamps, and history deal IDs, plus server-side reporting queries or materialized summaries if needed.