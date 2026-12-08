from pydantic_settings import BaseSettings
from functools import lru_cache
import platform


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "mysql+pymysql://root:saniter@localhost:3306/research_system_py?charset=utf8mb4"

    # JWT
    SECRET_KEY: str = "dJ41EeKlvlx9hC37ryKbGOJOOAUAjdq/U5Y92mNmKV4="
    JWT_EXPIRED_SECONDS: int = 604800
    BCRYPT_STRENGTH: int = 10

    # AES
    AES_KEY: str = "5b954b60e3f601aafb413415c91c4629ed509dbff1aa064cf75b90ac67d175fb"
    AES_SALT: str = "68ef1d353f8772d3"

    # WeChat Mini Program
    WX_APPID: str = ""
    WX_APP_SECRET: str = ""

    # WeChat Pay
    WXPAY_APP_ID: str = ""
    WXPAY_MERCHANT_ID: str = ""
    WXPAY_API_V3_KEY: str = ""
    WXPAY_NOTIFY_URL: str = ""
    WXPAY_SERIAL_NO: str = ""
    WXPAY_PRIVATE_KEY_PATH: str = "app/cert/wechat/apiclient_key.pem"

    # Alipay
    ALIPAY_APP_ID: str = ""
    ALIPAY_GATEWAY_HOST: str = "openapi-sandbox.dl.alipaydev.com"
    ALIPAY_SIGN_TYPE: str = "RSA2"
    ALIPAY_ALIPAY_PUBLIC_KEY: str = ""
    ALIPAY_MERCHANT_PRIVATE_KEY: str = ""

    # SMS (Huawei Cloud)
    SMS_APP_ID: str = ""
    SMS_SECRET_KEY: str = ""
    SMS_EXPIRED_SECONDS: int = 180

    # File Storage
    FILE_STORAGE_PATH_LINUX: str = "/home/bupt/ResearchSystem/files"
    FILE_STORAGE_PATH_WINDOWS: str = "D:/tmp"
    FILE_SIZE_LIMIT_MB: int = 10

    # GeoIP
    GEOIP_DIR: str = "GeoLite2-City"

    # Feature flags
    TEST_PAYMENT: bool = False
    TEST_AUTH: bool = True

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE_MAX_SIZE_MB: int = 10
    LOG_FILE_BACKUP_COUNT: int = 10

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

    @property
    def file_storage_path(self) -> str:
        if platform.system() == "Windows":
            return self.FILE_STORAGE_PATH_WINDOWS
        return self.FILE_STORAGE_PATH_LINUX


@lru_cache()
def get_settings() -> Settings:
    return Settings()
