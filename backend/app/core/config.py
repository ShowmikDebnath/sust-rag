from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    gemini_api_key: str = ""
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    frontend_origin: str = "http://localhost:5500"

    model_config = SettingsConfigDict(env_file=".env")
    gemini_ocr_model: str
    embedding_model: str = "BAAI/bge-m3"


settings = Settings()

