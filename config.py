"""
Pillora Configuration Module

Loads and validates environment variables for the Pillora pharmacy management system.
"""

import os
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings


class Config(BaseSettings):
    """Main configuration class for Pillora."""

    # Supabase Configuration
    supabase_url: str = Field(..., env="SUPABASE_URL")
    supabase_key: str = Field(..., env="SUPABASE_KEY")
    supabase_service_key: str = Field(..., env="SUPABASE_SERVICE_KEY")

    # Twilio Configuration
    twilio_account_sid: str = Field(..., env="TWILIO_ACCOUNT_SID")
    twilio_auth_token: str = Field(..., env="TWILIO_AUTH_TOKEN")
    twilio_whatsapp_number: str = Field(..., env="TWILIO_WHATSAPP_NUMBER")

    # Bland.ai Configuration
    blandai_api_key: str = Field(..., env="BLANDAI_API_KEY")

    # OpenAI Configuration
    openai_api_key: str = Field(..., env="OPENAI_API_KEY")

    # Pharmacy Details
    pharmacy_name: str = Field(default="Pillora", env="PHARMACY_NAME")
    pharmacy_phone: str = Field(..., env="PHARMACY_PHONE")
    pharmacist_whatsapp: str = Field(..., env="PHARMACIST_WHATSAPP")
    pharmacist_name: str = Field(..., env="PHARMACIST_NAME")

    # Application Configuration
    base_url: str = Field(default="http://localhost:8000", env="BASE_URL")
    environment: str = Field(default="development", env="ENVIRONMENT")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment.lower() == "production"

    @property
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.environment.lower() == "development"


# Create singleton config instance
config = Config()
