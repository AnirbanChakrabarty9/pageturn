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
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
