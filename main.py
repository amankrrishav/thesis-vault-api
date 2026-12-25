from enum import StrEnum
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Path, Query, status
from pydantic import AfterValidator, BaseModel, Field

from sqlalchemy import select, or_
from database import DbDep
from models import CategoryRow, EntryRow, UserRow

from sqlalchemy.exc import IntegrityError
from pwdlib import PasswordHash

from datetime import datetime, timezone, timedelta
import jwt
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError

from config import settings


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



class SignupInput(BaseModel):
    email: Annotated[str, Field(min_length=3, max_length=256)]
    password: Annotated[str, Field(min_length=8, max_length=128)]

class SignupOutput(BaseModel):
    id: int
    email: str

password_hash = PasswordHash.recommended()



##comes from server
SECRET_KEY = settings.secret_key

class TokenOutput(BaseModel):
    access_token: str
    token_type: str

#tokenUrl is path of route that gives out tokens.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")




app = FastAPI(title="Thesis Vault API")




@app.get("/")
def read_root():
    return {"message": "Thesis Vault API"}


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: DbDep): ## here oauth2_scheme rejects the missing token    
    try:
        check_token=jwt.decode(token,SECRET_KEY, algorithms=["HS256"])
        check_token_data_in_db = db.get(UserRow,int(check_token["sub"]))
        if check_token_data_in_db is None:
            raise HTTPException(
                status_code=401,
                detail="Couldn't validate Credentials.",
                headers={"WWW-Authenticate": "Bearer"}
            )
        return check_token_data_in_db    
    except InvalidTokenError:
        raise HTTPException(
            status_code = 401,
            detail="Couldn't validate Credentials.",
            headers={"WWW-Authenticate": "Bearer"}
        )

CurrentUser = Annotated[UserRow, Depends(get_current_user)] ## needs a class-type instead of str so that this do-not cause parse-err in other methods


## a missing category is 422: valid JSON, but the reference points nowhere
def check_category(category_id: int | None, db: DbDep) -> None:
    if category_id is not None and db.get(CategoryRow, category_id) is None:
        raise HTTPException(
            status_code=422,
            detail="category_id does not exist",
        )


## post creates something, that's why it needs a status_code
@app.post("/entries", status_code=status.HTTP_201_CREATED, response_model=StoredEntry)
def create_entry(entry: Entry, db: DbDep, user: CurrentUser):
    check_category(entry.category_id, db)
    row = EntryRow(**entry.model_dump(mode="json"), user_id = user.id) ##server side filled data
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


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
## icontains is case insensitive
@app.get("/entries", response_model=list[StoredEntry])
def get_entries(common_search: Annotated[CommonSearch, Depends()], db: DbDep, user: CurrentUser):
    ## search is the new param, so it wins when both are sent
    term = common_search.search or common_search.q
    query = select(EntryRow).where(EntryRow.user_id == user.id).order_by(EntryRow.id)
    if term:
        query = query.where(
            or_(
                EntryRow.symbol.icontains(term, autoescape=True),
                EntryRow.thesis.icontains(term, autoescape=True),
            )
        )
    return db.scalars(query).all()


@app.get("/entries/{entry_id}", response_model=StoredEntry)
def get_entry(entry_id: Annotated[int, Path(title="Entry ID", ge=1)], db: DbDep, user: CurrentUser):
    row = db.get(EntryRow, entry_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(
            status_code=404,
            detail="404 ERROR ! -> ID not found",
        )
    return row  
        

## put replaces the whole entry and keeps the same id
@app.put("/entries/{entry_id}", response_model=StoredEntry)
def put_entries(
    entry_id: Annotated[int, Path(title="Entry ID", ge=1)],
    entry: Entry,
    db: DbDep,
    user: CurrentUser
):
    check_category(entry.category_id, db)
    
    row = db.get(EntryRow, entry_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(
            status_code=404,
            detail="ID not found !",
        )
    
    for key,value in entry.model_dump(mode="json").items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return row


## 204 has no body, so the function returns nothing
@app.delete("/entries/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_entries(entry_id: Annotated[int, Path(title="Entry ID", ge=1)], db: DbDep, user: CurrentUser):
    row = db.get(EntryRow, entry_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(
            status_code=404,
            detail="404- Not Found",
        )
    db.delete(row)
    db.commit()


@app.post("/categories", status_code=status.HTTP_201_CREATED, response_model=StoredCategory)
def create_category(category: Category, db: DbDep, user:CurrentUser):
    row = CategoryRow(name=category.name)
    db.add(row)
    db.commit()
    ## commit expired the row, refresh reloads id and name
    db.refresh(row)
    return row


@app.get("/categories", response_model=list[StoredCategory])
def get_categories(db: DbDep, user: CurrentUser):
    return db.scalars(select(CategoryRow).order_by(CategoryRow.id)).all()


@app.get("/categories/{category_id}", response_model=StoredCategory)
def get_category_id(category_id: Annotated[int, Path(gt=0)], db: DbDep, user: CurrentUser):
    row = db.get(CategoryRow, category_id)
    if row is None:
        raise HTTPException(
            status_code=404,
            detail="404 Error",
        )
    return row


def normalise_email(email: str) -> str:
    return email.strip().lower()


@app.post("/signup", status_code=status.HTTP_201_CREATED, response_model=SignupOutput)
def signup(user: SignupInput, db: DbDep):
    row = UserRow(
        email = normalise_email(user.email),
        hashed_password = password_hash.hash(user.password)
    )
    db.add(row)
    try:
        db.commit()
    ## integrity check
    except IntegrityError:
    ## failed commit && session open will break session, so undo first
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="email already exists in our Systems."
        )
    db.refresh(row)
    return row


##login creates nothing so 200 OK
@app.post("/login", response_model=TokenOutput)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbDep):
    email = normalise_email(form.username)
    row = db.scalars(select(UserRow).where(UserRow.email == email)).first()
    if row is not None and password_hash.verify(form.password, row.hashed_password): ##made this more cleaner than using same raise 2 times
        auth_pass = jwt.encode({"sub": str(row.id), "exp": datetime.now(timezone.utc) + timedelta(hours=.5)},        
            SECRET_KEY,
            algorithm="HS256"
        )
        return TokenOutput(access_token=auth_pass, token_type="bearer")
    raise HTTPException(
        status_code=401,
        detail="Wrong email or password !",
        headers={"WWW-Authenticate": "Bearer"},
    )


@app.get("/me", response_model=SignupOutput)
def get_user(user: CurrentUser):
    return user