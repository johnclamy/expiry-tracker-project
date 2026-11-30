from collections.abc import AsyncIterator
from pathlib import Path
from sqlmodel import SQLModel
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker


# Define the database URL
BASE_DIR = Path(__file__).resolve().parent
DATABASE_URL = f"sqlite+aiosqlite:///{BASE_DIR / 'app.db'}"


# Create the async engine
engine = create_async_engine(DATABASE_URL, echo=True) # ** Set to False in production **


# Create a session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


# Dependency for FastAPI routes
async def get_db() -> AsyncIterator[AsyncSession]:
    """
    Dependency that provides a database session to your routes.
    Usage in routes: db: AsyncSession = Depends(get_db)
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()  # Commit the transaction if no exceptions occur
        except Exception:
            await session.rollback()  # Rollback the transaction in case of an exception
            raise  # Re-raise the exception to be handled by FastAPI's exception handlers
        # AsyncSessionLocal() will automatically close the session when exiting the context manager
