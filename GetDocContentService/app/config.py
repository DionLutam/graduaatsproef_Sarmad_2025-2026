
from pydantic_settings import BaseSettings
from pydantic import Field #voor defaults
from typing import Dict #voor type_check

class Settings(BaseSettings):
    #class attributes worden aangemaakt die dan door pydantic worden gevuld mbv .env file

    #DATABASE

    db_server: str 
    db_name: str = "EtlDB"
    db_user: str
    db_password: str
    db_driver: str = "ODBC Driver 17 for SQL Server"

    #WORKER
    worker_name: str = "jsa"
    worker_poll_interval: int = Field(default= 2, ge=1 ) #dit is een constraint dat het niet kleiner mag zijn dan 1

    #MIRTH

    mirth_urls: Dict[str, str] = Field(
        default={"primuz.transactiondetail": "http://srvmirthtst9000:7040/services/WSUZBrusselCoZoEHR"} #task_type is gelinked aan de juiste mirth url
    )
    mirth_timeout_connect: int = Field(default=5, ge=1)
    mirth_timeout_read: int = Field(default=30, ge=1)

    #LOGGING
    #log wordt elke dag aangemaakt, na 7dagen verwijdert

    log_level: str = "INFO"
    log_file_path: str = "logs/worker.log"
    log_rotation: str = "1 day"
    log_retention: str = "7 days"

    #CONFIG

    class Config:
        env_file = ".env"

def get_settings() -> Settings:
    return Settings()


