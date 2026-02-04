"""
Configuration Management
"""
import os
import yaml
from typing import List
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    """Application settings"""
    
    # App settings
    app_name: str = "MasTranslator"
    debug: bool = True
    host: str = "0.0.0.0"
    port: int = 8000
    
    # Ollama/LLM settings
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3:8b")  # Best for Latin American Spanish
    ollama_timeout: float = 300.0
    llm_temperature: float = 0.3
    
    # Available models for testing (fitting 6GB VRAM)
    available_models: dict = {
        "llama3:8b": {"vram": "5.2GB", "desc": "Meta's multilingual model - BEST for Latin American Spanish", "score": "8/10"},
        "gemma2:9b": {"vram": "5.5GB", "desc": "Google's translation model - Good terminology", "score": "7/10"},
        "qwen2.5:7b": {"vram": "4.7GB", "desc": "General multilingual - Terminology issues", "score": "5/10"},
        "mistral:7b-instruct": {"vram": "4.1GB", "desc": "Strong Spanish - Too verbose", "score": "4/10"},
    }
    
    # File settings
    upload_dir: str = os.getenv("UPLOAD_DIR", "./uploads")
    output_dir: str = os.getenv("OUTPUT_DIR", "./outputs")
    temp_dir: str = os.getenv("TEMP_DIR", "./temp")
    max_file_size: int = 50  # MB
    
    # OCR settings
    ocr_gpu: bool = True
    ocr_languages: List[str] = ["en", "es", "fr", "de", "zh_sim", "ja", "ko"]
    ocr_confidence_threshold: float = 0.5
    
    # Translation settings
    translation_batch_size: int = 10
    translation_chunk_size: int = 500
    
    # CORS
    cors_origins: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
    ]
    
    # Supported languages
    supported_languages: List[dict] = [
        {"code": "en", "name": "English"},
        {"code": "es", "name": "Spanish"},
        {"code": "fr", "name": "French"},
        {"code": "de", "name": "German"},
        {"code": "it", "name": "Italian"},
        {"code": "pt", "name": "Portuguese"},
        {"code": "ru", "name": "Russian"},
        {"code": "zh", "name": "Chinese"},
        {"code": "ja", "name": "Japanese"},
        {"code": "ko", "name": "Korean"},
        {"code": "ar", "name": "Arabic"},
    ]
    
    class Config:
        env_file = ".env"


# Load settings from config.yaml if it exists
def load_config():
    """Load configuration from config.yaml"""
    config_path = "config.yaml"
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            config_data = yaml.safe_load(f)
            return config_data
    return {}


settings = Settings()
config_data = load_config()

# Override settings with config.yaml values if present
if config_data:
    if "app" in config_data:
        settings.host = config_data["app"].get("host", settings.host)
        settings.port = config_data["app"].get("port", settings.port)
        settings.debug = config_data["app"].get("debug", settings.debug)
    
    if "llm" in config_data:
        settings.ollama_base_url = config_data["llm"].get("base_url", settings.ollama_base_url)
        settings.ollama_model = config_data["llm"].get("model", settings.ollama_model)
        settings.llm_temperature = config_data["llm"].get("temperature", settings.llm_temperature)
    
    if "pdf" in config_data:
        settings.max_file_size = config_data["pdf"].get("max_file_size", settings.max_file_size)
    
    if "ocr" in config_data:
        settings.ocr_gpu = config_data["ocr"].get("gpu", settings.ocr_gpu)
        settings.ocr_languages = config_data["ocr"].get("languages", settings.ocr_languages)
    
    if "translation" in config_data:
        settings.translation_batch_size = config_data["translation"].get("batch_size", settings.translation_batch_size)
