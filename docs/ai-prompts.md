The following AI-assisted work was used to build this submission:

- "Build a complete Sales CRM API for the ten goals using the existing FastAPI and SQLAlchemy scaffold."
- "Implement role checks, lifecycle rules, immutable deal history, pagination, alerts, and dashboard queries."
- "Create a usable browser UI against the API."
- "Review the implementation and repair startup/runtime issues."

One generated implementation initially used an invalid token expiration expression. It was replaced with an explicit UTC timestamp and retested.