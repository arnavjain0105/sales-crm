# How I organized the work

I worked from the core data and rules outward. Later features depend on those basics, so authentication and deal-stage rules came before dashboards and bulk actions.

## Work order

1. **Project setup:** start the API and connect it to a database.
2. **Data model:** add users, companies, deals, collaborators, history, and alert dismissals.
3. **Sign-in and permissions:** identify the user and check access on the server.
4. **Main CRM actions:** create and edit records, move deals through stages, and reopen closed deals.
5. **Working with the pipeline:** add collaborators, search and filter deals, perform bulk actions, and export a CSV.
6. **Overview and reminders:** calculate dashboard figures and show overdue-deal alerts.
7. **Browser and delivery:** build the pages, add demo records, deploy to Render, and write the documentation.

## Estimate compared with actual time

The assignment suggested about 12 hours. I did not keep reliable start/stop time records for each work session, so I cannot honestly give exact actual hours or say that each estimate was met. The order above is the order I followed; the numbers below are rough planning estimates, not a time sheet:

| Work | Rough estimate |
|---|---:|
| Setup and data model | 3 hours |
| Login, permissions, and deal rules | 4 hours |
| Search, bulk actions, reports, and alerts | 3.5 hours |
| Browser, deployment, and documentation | 1.5 hours |

Deployment and debugging took extra attention, including fixing how the browser loads its files under the `/app/` URL.

## What I left out

I did not build the optional stretch ideas. I focused on the ten required features rather than starting extra features before the core app worked.
