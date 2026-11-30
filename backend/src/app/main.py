from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from .data.db import engine, SQLModel
import uvicorn


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup code here
    print("🚀 Starting up the FastAPI application...")

    # Create database tables automatically on startup
    async with engine.begin() as conn:
        # Use SQLModel.metadata to create all tables
        await conn.run_sync(SQLModel.metadata.create_all)
        
    print("✅ Database tables checked/created.")
    yield

    # Shutdown code here
    print("🪂 Shutting down the FastAPI application...")
    await engine.dispose()


app = FastAPI(
    title="Food Delivery App",
    description="This is a food delivery application built with FastAPI.",
    version="0.0.1",
    lifespan=lifespan
)


# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get('/')
def root():
    return { 'message': 'testing food delivery app from main.py'}


if __name__ == '__main__':
    uvicorn.run(__name__ + ":app", host='0.0.0.0', port=8000, reload=True)
