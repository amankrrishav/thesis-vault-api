# Thesis Vault API

A personal API for organising stock research. Keep a thesis for every stock you track: why you like it, the price you would buy at, the risks, and where it stands (watching, researching, bought or avoided). Group entries into categories.

Each user's entries are private. Nobody else can read, edit or delete them. Categories are shared by all users.

> **Status:** Deployed On Render(--render database stops working after 30days from 26/12/26)

## Idea

```
Neoclouds          <- category
  └── NBIS         <- entry: thesis, buy-below price, risks, status
```

## Current features

- Signup and login with Argon2 password hashing and JWT (tokens last 30 minutes)
- Create, list, read, replace and delete entries
- Search entries by symbol or thesis, for example `?search=bank`
- Per-user privacy for entries
- Input validation, for example `buy_below` must be above 0
- Shared categories (login required to create one)

## Routes

| Method | Path | Login required |
|---|---|---|
| POST | `/signup` | No |
| POST | `/login` | No |
| GET | `/me` | Yes |
| POST, GET | `/entries` | Yes |
| GET, PUT, DELETE | `/entries/{entry_id}` | Yes |
| POST | `/categories` | Yes |
| GET | `/categories`, `/categories/{category_id}` | Yes |


## Tech stack

- Python, FastAPI, Pydantic
- PostgreSQL with SQLAlchemy
- JWT auth (PyJWT), password hashing (pwdlib)

## Run locally

You need Python and a running PostgreSQL server.

1. Install the packages:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Create the database and tables. `schema.sql` drops existing tables first, so use it only on a new or disposable database.

```bash
createdb thesis_vault
psql thesis_vault -f schema.sql
```

3. Create a `.env` file in the project folder. Put your own database username in the URL, and use the output of `openssl rand -hex 32` as the key.

```text
DATABASE_URL=postgresql+psycopg://your_username@localhost/thesis-vault-api
SECRET_KEY=paste_your_generated_key_here
```

4. Start the server:

```bash
fastapi dev main.py
```

Then open http://127.0.0.1:8000/docs for the interactive API docs. To use protected routes, click **Authorize** and enter your email in the `username` box.
