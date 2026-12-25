from typing import Annotated
from fastapi import Depends
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from config import settings


engine = create_engine(settings.database_url, echo=False)

def get_db():
    with Session(engine) as session:
        yield session

DbDep = Annotated[Session, Depends(get_db)]