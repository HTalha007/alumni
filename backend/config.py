import os
from pathlib import Path
from typing import Dict


def _load_dotenv_file(env_path: Path) -> Dict[str, str]:
    """
    Harici python-dotenv bağımlılığı olmadan yerel .env dosyasını çalışma zamanında okur.
    Var olan sistem ortam değişkenlerinin üzerine yazmaz.
    """
    loaded: Dict[str, str] = {}
    if not env_path.exists() or not env_path.is_file():
        return loaded

    try:
        with env_path.open("r", encoding="utf-8") as handle:
            for raw_line in handle:
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key:
                    loaded[key] = value
                    os.environ.setdefault(key, value)
    except Exception:
        pass
    return loaded


BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

# Önce backend/.env, ardından proje kökü .env dosyası (varsa) yüklenir
_load_dotenv_file(BASE_DIR / ".env")
_load_dotenv_file(PROJECT_ROOT / ".env")


class Settings:
    @property
    def mail_provider(self) -> str:
        return os.getenv("MAIL_PROVIDER", "mailtrap").strip().lower()

    @property
    def mailtrap_host(self) -> str:
        return os.getenv("MAILTRAP_HOST", "sandbox.smtp.mailtrap.io").strip()

    @property
    def mailtrap_port(self) -> int:
        try:
            return int(os.getenv("MAILTRAP_PORT", "587").strip())
        except ValueError:
            return 587

    @property
    def mailtrap_username(self) -> str:
        return os.getenv("MAILTRAP_USERNAME", "").strip()

    @property
    def mailtrap_password(self) -> str:
        return os.getenv("MAILTRAP_PASSWORD", "").strip()

    @property
    def mail_from_email(self) -> str:
        return os.getenv("MAIL_FROM_EMAIL", "noreply@alumni.istanbul.edu.tr").strip()

    @property
    def mail_from_name(self) -> str:
        return os.getenv("MAIL_FROM_NAME", "Istanbul Universitesi Mezun Platformu").strip()

    @property
    def frontend_base_url(self) -> str:
        return os.getenv("FRONTEND_BASE_URL", "http://localhost:5173").strip().rstrip("/")

    @property
    def qr_api_base_url(self) -> str:
        return os.getenv(
            "QR_API_BASE_URL",
            "https://api.qrserver.com/v1/create-qr-code/"
        ).strip()

    @property
    def is_mailtrap_configured(self) -> bool:
        placeholders = {"", "your_mailtrap_username", "your_mailtrap_password"}
        return (
            self.mailtrap_username not in placeholders
            and self.mailtrap_password not in placeholders
        )


settings = Settings()
