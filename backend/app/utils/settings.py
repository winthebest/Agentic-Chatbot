from functools import lru_cache 
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings 

class Settings(BaseSettings):
    llm_provider : str = "ollama"
    ollama_base_url : str = "http://localhost:11434"
    ollama_model : str = "qwen2.5-coder:7b"

    gemini_api_key : str | None = None
    gemini_model : str = "gemini-1.5-flash"


    allow_origins : List[str] = ["http://localhost:5173"] 

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

    @field_validator("allow_origins", mode="before")
    @classmethod 
    def split_origins(cls, value: List[str | str]) -> List[str]:
        if isinstance(value, list):
            return value
        return [origin.strip() for origin in value.split(",") if origin.strip()]

@lru_cache
def get_settings() -> Settings:
    return Settings()
