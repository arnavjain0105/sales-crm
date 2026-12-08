# How the app is put together

The app has three main parts:

1. **The browser pages** are in `frontend/`. They show the interface and send requests when someone signs in or works with deals.
2. **The API** is in `backend/app/main.py`. It checks requests, applies the business rules, and sends data back to the browser.
3. **The database** stores users, companies, deals, and their history. SQLAlchemy connects the Python API to the database.

Render runs the API and serves the browser files from the same web service. The browser uses the same website address for API requests. GitHub stores the code and deployment settings.

## Example: opening the dashboard

1. The browser asks the API for `/dashboard`.
2. The API checks the sign-in token and identifies the user.
3. The API reads the user's permitted deals and works out the totals and breakdowns.
4. It sends the results back as JSON, and the browser displays them.

The same idea applies when a rep changes a deal stage: the API checks that the rep may access the deal and that the requested stage move is allowed, saves the change, and records the event in the deal history.

## Things not included

I built the ten required features, not the optional extras. The app does not connect to email, create proposal documents, assign territories, forecast quarters, add custom fields, schedule tasks, score leads, detect duplicates, or calculate commissions.
