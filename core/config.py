import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    db_url: str = "sqlite+aiosqlite:///./job_agent.db" # Defaulting to SQLite for easier local setup if postgres isn't running, can swap to postgresql+asyncpg
    openai_api_key: str = ""
    # Note: Using sqlite+aiosqlite because pure SQLAlchemy with asyncpg requires a running Postgres server.
    # We will assume a local SQLite DB for MVP unless PostgreSQL is explicitly requested for the demo.
    
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()
