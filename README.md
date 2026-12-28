# MMAS — Mess Management and Audit System (Python + HTML)

A complete, zero-dependency **Python 3.11 + SQLite + HTML/CSS/Vanilla JS** full-stack implementation of all 17 workflows from the MMAS Process Workflows specification, including the climate- and location-aware intelligent meal recommendation engine.

## Quick Start

```bash
python3 app.py
```

Open `http://localhost:3000`. The SQLite database (`data/mmas_py.sqlite`) is created and seeded automatically on first launch with 31 DES/MES stations, 18 food items, 38 desi Pakistani dishes, attendance history, purchases, deliveries, Sunday counts, audit findings, and an immutable audit trail.

## Demo Sign-In

Use the **Role Switcher** or **Username + PIN** (all demo accounts share PIN `1234`):

- `incharge_s11` — Station in-charge (S11)
- `cook_s11` — Cook / Sepoy (S11)
- `imran_raza`, `hamza_awan`, `usman_malik` — Committee members (S11)
- `accounts_hq` — Accounts officer
- `hq_officer` — HQ officer (DC Messing)
- `auditor_hq` — Audit inspector

## Architecture

- `app.py` — HTTP server entry point (`0.0.0.0:3000`)
- `mmas/security.py` — scrypt PIN hashing, HMAC-SHA256 Bearer tokens, RBAC, separation of duties, CSV formula neutralization
- `mmas/db.py` — SQLite schema & 31-station seed data (WAL mode, parameterized queries)
- `mmas/engine.py` — Stock ledger, 14-check warning score engine, Section 10 targets, Open-Meteo weather integration & meal planner (daily meat guarantee, milk tea & desi breakfasts)
- `mmas/server.py` — REST API (incl. one-rating-per-login feedback deduplication) & path-confined static file serving
- `templates/index.html` — Pure HTML5 application shell
- `static/styles.css` — Self-contained responsive civic-operations stylesheet
- `static/app.js` & `static/views.js` — Client state, inline SVG charts, offline queue & all 17 workflow screens
