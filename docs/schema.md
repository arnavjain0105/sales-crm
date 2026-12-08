# How the data is stored

The database has six tables. IDs connect related records, so a deal can point to its company and owner without copying all their details into the deal.

## Users

`users` stores each person's ID, email, name, password hash, and role (`manager` or `rep`). Email is unique, so two accounts cannot use the same address.

Columns: `id` (36-character string), `email` (string, unique and indexed), `name` (string), `password_hash` (string), and `role` (string).

One user can own many companies and many deals.

## Companies

`companies` stores an ID, name, industry, website, owner ID, archived status, and created/updated dates.

Columns: `id` (36-character string), `name` (string), `industry` (string), `website` (optional string), `owner_id` (string linked to a user), `archived` (true/false), `created_at` (date and time), and `updated_at` (date and time).

One company can have many deals. Archiving hides a company from the usual list but keeps its records.

## Deals

`deals` stores an ID, company ID, title, value, expected close date, date that close date last changed, owner ID, stage, previous open stage when closed, and created/updated dates.

Columns: `id` (36-character string), `company_id` (string linked to a company), `title` (string), `value` (NUMERIC with up to 12 digits and 2 decimal places), `expected_close_date` (date), `close_date_changed_at` (date and time), `owner_id` (string linked to a user), `stage` (string), `closed_stage` (optional string), `created_at` (date and time), and `updated_at` (date and time).

The value uses `NUMERIC(12,2)` so money is stored to two decimal places without floating-point rounding. A deal belongs to one company and has one owner.

## Collaborators

`deal_collaborators` connects deals and users. It has a deal ID and user ID as a combined key; both are 36-character strings linked to their parent records. This is a many-to-many relationship: one deal can have several collaborators, and one person can collaborate on several deals.

## Deal history

`deal_history` stores the deal ID, event type, old and new values, reason or note, the user who made the change, and the time it happened.

Columns: `id` (36-character string), `deal_id` (string linked to a deal), `event_type` (string), `old_value` (optional string), `new_value` (optional string), `reason` (optional text), `actor_id` (string linked to a user), and `created_at` (date and time). The app has no route for editing or deleting a history entry.

**Current limitation:** deleting a deal also deletes its related history. If the history must survive deal removal, deletion should be changed to soft deletion (marking a deal deleted instead of removing its database row).

## Alert dismissals

`alert_dismissals` stores which user dismissed an alert, when they dismissed it, and the deal's expected close date at that time.

Columns: `id` (36-character string), `deal_id` and `user_id` (strings linked to their parent records), `dismissed_at` (date and time), and `dismissed_close_date` (date). A user can have only one dismissal record per deal. If the close date changes and later becomes overdue again, the alert can show again.

## Where rules are checked

The database enforces unique IDs, unique emails, and links between records. The API enforces rules that depend on the person or the requested action, such as who can see a deal and which stage move is allowed.

The app calculates weighted deal value when it builds a report instead of saving a second copy of that number. This avoids stored totals becoming out of date when a deal changes.

With much more data, deal searches and dashboard totals would need more database indexes and carefully optimized queries. The app currently does not use a separate reporting database.
