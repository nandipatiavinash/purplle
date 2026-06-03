import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    # App Settings
    APP_NAME: str = "Purplle CCTV Analytics API"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # Base Paths
    # Fallback to the current directory's parent folder structures
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    
    # CCTV Clips directory - absolute path to the workspace's CCTV Footage folder
    VIDEO_DIR: Path = BASE_DIR / "CCTV Footage"
    
    # Database Settings
    # Use SQLite database file in the workspace directory
    DATABASE_URL: str = f"sqlite:///{BASE_DIR}/purplle_analytics.db"

    # Computer Vision Settings
    YOLO_MODEL: str = "yolo11n.pt"  # Will auto-download YOLO11 nano model
    CONFIDENCE_THRESHOLD: float = 0.25
    IOU_THRESHOLD: float = 0.45
    FRAME_SKIP: int = 5  # Process every Nth frame to optimize CPU processing speed
    
    # Staff Classifier Settings (HSV upper body detection)
    # Ratio of black pixels required to classify a person as staff
    STAFF_BLACK_THRESHOLD: float = 0.35 
    
    # Port / Host Settings
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
