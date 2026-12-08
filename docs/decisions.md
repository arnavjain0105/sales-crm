# Choices I made

## 1. Keep the existing Python backend

I used FastAPI and SQLAlchemy because the project already had them set up. I did not add a different backend framework, which would have meant more setup without helping the CRM requirements.

## 2. Use a relational database

Companies, deals, users, and collaborators are connected records, so a relational database fits the data. PostgreSQL is supported for hosting.

## 3. Add SQLite for local development

The first plan assumed PostgreSQL would be needed everywhere. I changed that: local development can use SQLite so the app is easier to start without installing a database server. Render can use PostgreSQL through `DATABASE_URL`.

## 4. Store money as an exact decimal

Deal values use `NUMERIC(12,2)` in the database and Python `Decimal` in calculations. I avoided floating-point numbers because they can introduce small rounding errors in money.

## 5. Check permissions in the API

The browser can hide buttons, but that is not security: someone could still send a request directly. The API checks the user's role and whether they own or collaborate on each deal.

## 6. Keep a separate history table

Stage changes, notes, and ownership changes are stored as history entries. This makes it possible to see what happened instead of only seeing the latest deal state.

One limitation remains: deleting a deal removes its history too. To preserve history after deletion, I would mark deals as deleted rather than removing them.

## 7. Use a small browser app

I used plain HTML, CSS, and JavaScript instead of adding a frontend framework. That keeps the setup small for this project, though a larger product might benefit from a framework and a more extensive test suite.
