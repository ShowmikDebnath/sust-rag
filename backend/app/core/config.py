from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    gemini_api_key: str = ""
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    frontend_origin: str = "http://localhost:5500"

    model_config = SettingsConfigDict(env_file=".env")
    gemini_ocr_model: str
    embedding_model: str = "BAAI/bge-m3"
    min_score: float = 0.42      # below this, the question is treated as unanswerable
    answer_chunks: int = 4       # how many sources to give the model


settings = Settings()

