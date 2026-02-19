from pydantic_settings import BaseSettings
from pydantic import Field, ConfigDict
from typing import Optional
from urllib.parse import quote_plus


class Settings(BaseSettings):
    model_config = ConfigDict(
        env_file=".env",
        extra="ignore",
    )

    AWS_ACCESS_KEY_ID: str = Field('', env="AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY: str = Field('', env="AWS_SECRET_ACCESS_KEY")
    AWS_BUCKET: str = Field('', env="AWS_BUCKET")
    AWS_REGION: str = Field('', env="AWS_REGION")
    AWS_ENDPOINT: str = Field("s3.amazonaws.com", env="AWS_ENDPOINT")
    AWS_SECURE: bool = Field(False, env="AWS_SECURE")

    # Database Settings d
    POSTGRES_SERVER: str = Field("localhost", env="POSTGRES_SERVER")
    POSTGRES_USER: str = Field("postgres", env="POSTGRES_USER")
    POSTGRES_PASSWORD: str = Field("postgres", env="POSTGRES_PASSWORD")
    POSTGRES_DB: str = Field("postgres", env="POSTGRES_DB")
    POSTGRES_PORT: int = Field(5432, env="POSTGRES_PORT")
    SQLALCHEMY_DATABASE_URI: Optional[str] = Field('', env="SQLALCHEMY_DATABASE_URI")

    CALLBACK_URL: str = Field("http://localhost:8000/callback", env="CALLBACK_URL")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # URL-encode password automatically
        encoded_password = quote_plus(self.POSTGRES_PASSWORD)

        # Build SQLAlchemy URI if not provided
        if not self.SQLALCHEMY_DATABASE_URI:
            self.SQLALCHEMY_DATABASE_URI = (
                f"postgresql+asyncpg://{self.POSTGRES_USER}:{encoded_password}"
                f"@{self.POSTGRES_SERVER}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
            )

settings = Settings()
