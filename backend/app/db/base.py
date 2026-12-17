from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Parent class for all tables. SQLAlchemy uses it to keep a list
    of every table we define, so it can create them all at once."""


