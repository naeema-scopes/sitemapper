from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings

sync_engine = create_engine(settings.SYNC_DATABASE_URL, echo=False)
SyncSession = sessionmaker(bind=sync_engine)


def get_sync_db():
    session = SyncSession()
    try:
        yield session
    finally:
        session.close()
