from typing import Annotated
from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

## echo = True is fine until auth added 
engine = create_engine("postgresql+psycopg://macbookm4@localhost/thesis_vault", echo=True)

def get_db():
    with Session(engine) as session:
        yield session

DbDep = Annotated[Session, Depends(get_db)]