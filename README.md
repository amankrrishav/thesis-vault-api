# Thesis Vault API

A personal API for organising stock research on Indian markets. Group your ideas into categories and sub-categories, and keep a thesis for every stock you track: why you like it, the price you would buy at, the risks, and where it stands (watching, researching, bought or avoided).

Each user has their own private data. Nobody can read or edit another user's categories or entries.

> **Status:** early development. Started Dec 1, 2026. Built while learning FastAPI .

## Idea

```
Banking                      <- category
  └── Private banks          <- sub-category
        └── HDFCBANK         <- entry: thesis, buy-below price, risks, status
```



## Planned features

- Signup and login with hashed passwords and JWT
- Category and sub-category CRUD (a sub-category is a category with a parent)
- Remaining entry CRUD (get by id, update, delete) and price validation (`buy_below` above 0)
- More filters and pagination, for example `?status=watching&search=bank&skip=0&limit=10`
- Summary endpoint: entries per status, per category
- Per-user data isolation

## Tech stack

- Python, FastAPI, Pydantic
- PostgreSQL with SQLAlchemy (planned)
- JWT auth (planned)
- Deployment on Render or Railway (planned)

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install "fastapi[standard]"
fastapi dev main.py
```

Then open http://127.0.0.1:8000/docs for the interactive API docs.
