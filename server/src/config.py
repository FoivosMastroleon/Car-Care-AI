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
    SESSION_CLEANUP_AFTER_DAYS: int = 30

    LOGIN_MAX_FAILURES_PER_EMAIL_AND_IP: int = 5
    LOGIN_EMAIL_AND_IP_WINDOW_MINUTES: int = 15
    LOGIN_MAX_FAILURES_PER_IP: int = 20
    LOGIN_IP_WINDOW_MINUTES: int = 15
    LOGIN_MAX_FAILURES_PER_EMAIL: int = 30
    LOGIN_EMAIL_WINDOW_MINUTES: int = 60


    CLOUDINARY_CLOUD_NAME: str = ""
    CLOUDINARY_API_KEY: str = ""
    CLOUDINARY_API_SECRET: str = ""

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_THINKING_LEVEL: str = "minimal"
    AI_DAILY_MESSAGE_LIMIT: int = 20
    # Conversations untouched for this long are deleted, messages and all.
    CHAT_RETENTION_DAYS: int = 180
    # Fernet key that encrypts chat titles and messages in the database. Required, like JWT_SECRET_KEY.
    # Losing it makes every stored chat unreadable, so keep a copy somewhere safe.
    CHAT_ENCRYPTION_KEY: str


    FRONTEND_URL: str = "http://localhost:5173"
    ENVIRONMENT: str = "development" 
    DEBUG: bool = True


settings = Settings()    