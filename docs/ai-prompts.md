# How I used AI

I used Github CoPilot as a coding helper to build and debug the CRM. These are the main requests I gave it, in order. Some are shortened to the essential instruction so they are easy to scan.

## Build the required features

1. “Build this in the sales-crm folder and do the first 10 things only, not the stretch ideas. Make changes in the files already created and push into GitHub as required.”
2. “Do all the things out of these that you can do, and the rest tell me step by step what to do.”
3. I asked how to finish the Render deployment steps and where to enter the database URL.

## Fix and verify the deployed app

4. I reported that the deployed `/app/` page showed a blank white screen. The first HTML version loaded its CSS and JavaScript from the wrong paths. I changed those paths to work under `/app/`, pushed the fix, and confirmed the app loaded.
5. I asked whether the required documentation files were complete, then asked for them to be rewritten so I could explain them easily.

## What went wrong and what I changed

- An early version of the token expiration code had an incorrect expression. I corrected it to use an explicit expiration timestamp and checked that login worked.
- The machine blocked a SQLAlchemy binary extension under its default Python setup. I used Python 3.12 for local validation instead.
- The frontend initially requested `/styles.css` and `/app.js` from the site root. The live app is mounted under `/app/`, so I changed the links to `/app/styles.css` and `/app/app.js`.

I reviewed and tested the generated changes rather than treating AI output as automatically correct. For example, I checked that the live login endpoint responded and that the browser files loaded after deployment.
