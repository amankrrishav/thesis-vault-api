
from enum import StrEnum
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Path, Query, status
from pydantic import AfterValidator, BaseModel, Field

from sqlalchemy import select
from database import DbDep
from models import CategoryRow


class Status(StrEnum):
    watching = "watching"
    researching = "researching"
    bought = "bought"
    avoided = "avoided"


class Entry(BaseModel):
    symbol: Annotated[str, Field(description="Symbol for a Stock.", min_length=1, max_length=20)]
    thesis: Annotated[str, Field(title="Thesis", description="Whats your thesis on this Stock ?", min_length=10)]
    risks: Annotated[str | None, Field(default=None, description="Risks of this Stock !", min_length=4)]
    category_id: int | None = None
    buy_below: Annotated[float | None, Field(default=None, description="The price must be greater than 0.", gt=0)]
    status: Status


class StoredEntry(Entry):
    id: int


class Category(BaseModel):
    name: Annotated[str, Field(title="Category name", min_length=1, max_length=50)]


class StoredCategory(Category):
    id: int


## in-memory storage, replaced by Postgres tables in Stage 3
next_id = 1
entries_list: list[StoredEntry] = []

##next_category_id = 1 --isnt needed now (db added)
categories_list: list[StoredCategory] = []


app = FastAPI(title="Thesis Vault API")


@app.get("/")
def read_root():
    return {"message": "Thesis Vault API"}


## a missing category is 422: valid JSON, but the reference points nowhere
def check_category(category_id: int | None) -> None:
    if category_id is None:
        return
    for category in categories_list:
        if category.id == category_id:
            return
    raise HTTPException(
        status_code=422,
        detail="category_id does not exist",
    )


## post creates something, that's why it needs a status_code
@app.post("/entries", status_code=status.HTTP_201_CREATED)
def create_entry(entry: Entry) -> StoredEntry:
    check_category(entry.category_id)

    global next_id
    data = entry.model_dump()
    stored_entry = StoredEntry(id=next_id, **data)
    entries_list.append(stored_entry)
    next_id += 1
    return stored_entry


## a blank search raises ValueError, which becomes a 422
def clean_search(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("search cannot be blank")
    return value


## one class holds both search params, FastAPI builds it for us
class CommonSearch:
    def __init__(
        self,
        ## deprecated alias, kept so old clients still work
        q: Annotated[
            str | None,
            Query(
                title="Query String",
                description="Deprecated. Use search instead.",
                alias="query-string",
                min_length=1,
                max_length=50,
                deprecated=True,
            ),
        ] = None,
        ## new param, AfterValidator rejects a blank value with 422
        search: Annotated[
            str | None,
            Query(
                title="search",
                description="Matches symbol or thesis.",
                min_length=1,
                max_length=100,
            ),
            AfterValidator(clean_search),
        ] = None,
    ):
        self.q = q
        self.search = search


## get returns 200 by default
@app.get("/entries")
def get_entries(common_search: Annotated[CommonSearch, Depends()]) -> list[StoredEntry]:
    ## search is the new param, so it wins when both are sent
    term = common_search.search or common_search.q
    if term:
        term = term.strip().lower()
        return [
            entry for entry in entries_list
            if term in entry.symbol.lower() or term in entry.thesis.lower()
        ]
    return entries_list


@app.get("/entries/{entry_id}")
def get_entry(entry_id: Annotated[int, Path(title="Entry ID", ge=1)]) -> StoredEntry:
    for entry in entries_list:
        if entry_id == entry.id:
            return entry
    raise HTTPException(
        status_code=404,
        detail="404 ERROR ! -> ID not found",
    )


## put replaces the whole entry and keeps the same id
@app.put("/entries/{entry_id}")
def put_entries(
    entry_id: Annotated[int, Path(title="Entry ID", ge=1)],
    entry: Entry,
) -> StoredEntry:
    check_category(entry.category_id)

    for i, stored in enumerate(entries_list):
        if stored.id == entry_id:
            temp_data = StoredEntry(**entry.model_dump(), id=entry_id)
            entries_list[i] = temp_data
            return temp_data
    raise HTTPException(
        status_code=404,
        detail="ID not found !",
    )


## 204 has no body, so the function returns nothing
@app.delete("/entries/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_entries(entry_id: Annotated[int, Path(title="Entry ID", ge=1)]):
    for i, stored in enumerate(entries_list):
        if stored.id == entry_id:
            entries_list.pop(i)
            return
    raise HTTPException(
        status_code=404,
        detail="404- Not Found",
    )


@app.post("/categories", status_code=status.HTTP_201_CREATED, response_model=StoredCategory)
def create_category(category: Category, db: DbDep):
    row = CategoryRow(name=category.name)
    db.add(row)
    db.commit()
## commit expired the row , refresh reloads id and name
    db.refresh(row)
    return row


@app.get("/categories", response_model=list[StoredCategory])
def get_categories(db: DbDep):
    return db.scalars(select(CategoryRow).order_by(CategoryRow.id)).all()


@app.get("/categories/{category_id}", response_model=StoredCategory)
def get_category_id(category_id: Annotated[int, Path(gt=0)], db: DbDep):
    row = db.get(CategoryRow, category_id)
    if row is None:
        raise HTTPException(
            status_code=404,
            detail="404 Error",
        )
    return row