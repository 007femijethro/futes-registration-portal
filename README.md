# FUTES CEESD registration portal

Private roster, shared SQLite database, attendance and atomic material issuance. No public self-registration.

## Start

Set a strong unique password in `.env` as `ADMIN_PASSWORD=...`. Run `docker compose up -d --build`. Access through an HTTPS reverse proxy to 127.0.0.1:8080; username `admin`. For local use open http://localhost:8080. Do not expose plain HTTP publicly.

## Import

Place verified CSV at `data/participants.csv` with columns `id,name,category,faculty,department,day`. Categories: Staff or Student. Use stable unique IDs. Run `docker compose exec portal python import_register.py data/participants.csv`. Re-import preserves attendance and collection. Do not commit the roster. Verify counts and identities before opening registration.

## Operations

Search by name, department or ID, mark present, then issue materials. Duplicate issuance is blocked by a conditional database update. Export CSV from dashboard. Back up the data directory with the service stopped. Shared admin credentials are intended for emergency trusted operators only; individual audit accounts are not implemented.
