from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str = "sqlite:///./carcare.db"
    JWT_SECRET_KEY: str 
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRATION_DAYS: int = 7
    SESSION_MAX_AGE_DAYS: int = 30
    REFRESH_REUSE_GRACE_SECONDS: int = 10


    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_THINKING_LEVEL: str = "minimal"
    AI_DAILY_MESSAGE_LIMIT: int = 20


    FRONTEND_URL: str = "http://localhost:5173"
    ENVIRONMENT: str = "development" 
    DEBUG: bool = True


settings = Settings()    