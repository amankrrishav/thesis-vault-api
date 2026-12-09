from enum import StrEnum

from fastapi import FastAPI, Path, Query, status, HTTPException
from pydantic import BaseModel, AfterValidator, Field
from typing import Annotated



class Status(StrEnum):
    watching = "watching"
    researching = "researching"
    bought = "bought"
    avoided = "avoided"


class Entry(BaseModel):
    symbol: Annotated[str, Field(description="Symbol for a Stock.",min_length=1,max_length=20)]
    thesis: Annotated[str , Field(title="Thesis",description="Whats your thesis on this Stock ?",min_length=10)]
    risks: Annotated[str | None, Field(default=None,description="Risks of this Stock !",min_length=4)]
    category_id: int | None = None
    buy_below: Annotated[float | None, Field(default=None,description="The price must be greater than 0.",gt=0)]
    status: Status


class StoredEntry(Entry):
    id: int


class Category(BaseModel):
    name: Annotated[str, Field(title="Category name",min_length=1,max_length=50)]

class StoredCategory(Category):
    id: int

    
next_id = 1
entries_list: list[StoredEntry] = []

categories_list: list[StoredCategory] =[]
next_category_id= 1


app = FastAPI(title="Thesis Vault API")


@app.get("/")
def read_root():
    return {"message": "Thesis Vault API"}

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

    
# post creates something, that's why it needs a status_code
@app.post("/entries", status_code=status.HTTP_201_CREATED)
def create_entry(entry: Entry) -> StoredEntry:
    check_category(entry.category_id)
    
    global next_id
    data = entry.model_dump()
    stored_entry = StoredEntry(id=next_id, **data)
    entries_list.append(stored_entry)
    next_id += 1
    return stored_entry


def clean_search(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("search cannot be blank")
    return value

    
# get returns 200 by default
@app.get("/entries")
def get_entries(
    q: Annotated[
        str | None,
        Query(
            title="Query String",
            description="This query string needs to match in either symbol or thesis in entry!",
            alias = "query-string",
            min_length=1,
            max_length=50,
            #pattern="^patterncontext$",
            deprecated=True, # search replaces query-string, and old clients keep working until you delete the old param
        ),
    ]= None,
    
    search: Annotated[
        str | None,
        Query(
            title="search",
            description="This string will search desired symbol or thesis.",
            min_length=1,
            max_length=100,
        ),
        AfterValidator(clean_search),
    ]= None,
) -> list[StoredEntry]:
     
    term = search or q
    if term:
        term = term.lower()
        return [
            entry for entry in entries_list
            if term in entry.symbol.lower() or term in entry.thesis.lower()
        ]
    return entries_list 


@app.get("/entries/{entry_id}")
def get_entry(entry_id: Annotated[
    int,
    Path(
        title="Entry ID.",
        ge=1,
    ),
]) -> StoredEntry:
    for entry in entries_list:
        if entry_id == entry.id:
            return entry 
    raise HTTPException(
        status_code=404,
        detail="404 ERROR ! -> ID not found",
    )    


@app.put("/entries/{entry_id}")
def put_entries(entry_id: Annotated[int, Path(title="Entry ID",ge=1)],entry: Entry) -> StoredEntry:
    check_category(entry.category_id)
    
    for i, stored in enumerate(entries_list):
        if stored.id == entry_id:
            temp_data= StoredEntry(**entry.model_dump(),id=entry_id)
            entries_list[i]= temp_data
            return temp_data
    raise HTTPException(
    status_code=404,
    detail="ID not found !"
    )


@app.delete("/entries/{entry_id}",status_code = status.HTTP_204_NO_CONTENT)
def delete_entries(entry_id: Annotated[
    int,
    Path(
        title="Entry ID",
        ge=1)
]):
    for i, stored in enumerate(entries_list):
        if stored.id == entry_id:
            entries_list.pop(i)
            return
    raise HTTPException(
        status_code=404,
        detail="404- Not Found"
    )


@app.post("/categories", status_code = status.HTTP_201_CREATED)
def create_category(category: Category)-> StoredCategory:
    global next_category_id
    category_data = category.model_dump()
    new_category_data = StoredCategory(**category_data, id=next_category_id)
    categories_list.append(new_category_data)
    next_category_id+=1
    return new_category_data


@app.get("/categories")
def get_categories()-> list[StoredCategory]:
    return categories_list
            
            
@app.get("/categories/{category_id}")
def get_category_id(category_id: Annotated[int, Path(gt=0)])-> StoredCategory:
    for category in categories_list:
        if category_id == category.id:
            return category
    raise HTTPException(detail="404 Error",status_code=404)