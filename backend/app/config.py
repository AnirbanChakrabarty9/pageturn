from urllib.parse import quote_plus

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # PostgreSQL
    postgres_user: str = "pageturn_user"
    postgres_password: str = "changeme"
    postgres_db: str = "pageturn"
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    # gRPC server
    grpc_port: int = 50051

    @property
    def database_url(self) -> str:
        """Build the database URL with URL-encoded credentials.

        URL-encodes credentials to safely handle special characters (@, !, $, etc)
        that might appear in passwords.
        """
        user = quote_plus(self.postgres_user)
        password = quote_plus(self.postgres_password)
        return (
            f"postgresql://{user}:{password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
