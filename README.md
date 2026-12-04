# EcoCircuits

EcoCircuits is a full-stack electronics pickup site. The branded pages are the public frontend; Django handles accounts, permissions, pickup requests, and the private admin area. SQLite is used for local development. PostgreSQL can be configured for a hosted deployment.

## Start locally on Windows

Double-click `run_local.bat`. It prepares the database, opens the site at http://127.0.0.1:8001/, and keeps the server running in the terminal. Leave that window open while using the site. This port is separate from the old project. To set up the first admin account, double-click `create_admin.bat` in another window and follow the prompts.

## Roles and flow

- Signup asks for name, email, password, and whether the person is a customer or collector. After signing in, they complete their contact and address profile.
- New accounts must verify their email with a 6-digit, 10-minute code before they can sign in. By default, local development prints the email and code in the server terminal. To send real email, set `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` (an email provider app password), and `DEFAULT_FROM_EMAIL`; the app switches to SMTP when the sender credentials are present. Keep these values in environment variables and never commit them.
- Collectors can sign in immediately. An admin must approve their profile before they can claim pickup requests.
- Customers create pickup requests with e-waste type, quantity, estimated weight, pickup postcode, and preferred time.
- Approved collectors see open requests for the postcodes they serve and can claim them. A claimed request is removed from the open list.
- Customers earn 10 reward points once a collector marks a pickup complete. Their balance and point history appear under Rewards.
- Pickup progress is recorded as dated checkpoints: request received, collector assigned, picked up, at local facility, recycling in progress, and completed. Customers see the timeline on their dashboard. Reward points are awarded when the request reaches completed.
- Admins review users and requests in the private staff area. The dashboard refreshes every 20 seconds.

To create the first administrator, run `python manage.py createsuperuser` from this folder using the project's Python environment. It asks for a username, email, phone number, and password; an address is not required. Public signup cannot create an admin account.

For PostgreSQL hosting, set `ECOCIRCUIT_DB=postgres` and `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and `POSTGRES_PORT`, then install `psycopg[binary]`. Never use the local development server or a development secret key for a public deployment.
