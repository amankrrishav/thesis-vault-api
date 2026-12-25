from pydantic_settings import BaseSettings, SettingsConfigDict

class TvSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")
    database_url: str
    secret_key: str
   
settings = TvSettings() ##just a editor warn -- but config works perfectly --check by -> python -c 'from config import settings; print(len(settings.secret_key), settings.database_url)'