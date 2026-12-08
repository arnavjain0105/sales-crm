AI assistance was used throughout this submission. Prompts are listed in chronological groups and describe the intent of the requests:

### Understanding and implementation

1. The pasted assignment was supplied with the request: "Pasted text #1 build this in the sales-crm folder and do the first 10 things only not the strecth ideas. make changes in the files already created and push into github as required."
2. "Build a complete Sales CRM API for the ten goals using the existing FastAPI and SQLAlchemy scaffold."
3. "Implement role checks, lifecycle rules, immutable deal history, pagination, alerts, and dashboard queries."
4. "Create a usable browser UI against the existing API."
5. "Review the implementation and repair startup/runtime issues."

### Bad output and correction

One generated backend implementation initially produced an invalid token expiration expression. The payload and signing logic were corrected to use an explicit UTC Unix timestamp and HMAC verification, then login was retested.

The local Python 3.15/SQLAlchemy binary combination was blocked by Application Control. This was initially treated as an application bug, then isolated to the environment; SQLAlchemy and the project environment were moved to a compatible Python 3.12 setup and retested.

The deployed frontend was initially missing mount-relative asset paths. The HTML was corrected from `/styles.css` and `/app.js` to `/app/styles.css` and `/app/app.js`, then committed and pushed.

The final repository and live API are outcomes of my review of the generated code, not unverified generated output.