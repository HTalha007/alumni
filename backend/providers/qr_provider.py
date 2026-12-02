from abc import ABC, abstractmethod
import base64
from datetime import datetime, timezone
from typing import Dict, Any
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from config import settings


class BaseQRProvider(ABC):
    """Dış QR Kod üretim sağlayıcıları (Out Services -> QR API) için soyut Provider arayüzü."""

    @abstractmethod
    def generate_qr(self, payload_text: str, size: int = 220) -> Dict[str, Any]:
        pass

    @abstractmethod
    def check_health(self) -> Dict[str, Any]:
        pass


class QRServerProvider(BaseQRProvider):
    """
    Ücretsiz harici QR Server API (https://api.qrserver.com/v1/create-qr-code/)
    somut Provider implementasyonu. API anahtarı gerektirmez.
    """

    def __init__(self, base_url: str):
        self.base_url = base_url

    def _build_url(self, payload_text: str, size: int = 220) -> str:
        params = urlencode(
            {
                "size": f"{size}x{size}",
                "margin": 8,
                "color": "0F2942",
                "bgcolor": "FAF9F6",
                "format": "png",
                "data": payload_text,
            }
        )
        return f"{self.base_url}?{params}"

    def generate_qr(self, payload_text: str, size: int = 220) -> Dict[str, Any]:
        external_url = self._build_url(payload_text=payload_text, size=size)
        timestamp = datetime.now(timezone.utc).isoformat()

        try:
            req = Request(
                external_url,
                headers={"User-Agent": "IstanbulUniversityAlumniPlatform/1.2"},
            )
            with urlopen(req, timeout=8) as resp:
                if resp.status == 200:
                    raw_bytes = resp.read()
                    b64_img = base64.b64encode(raw_bytes).decode("ascii")
                    return {
                        "provider": "qrserver_api",
                        "source": "server_fetched_data_uri",
                        "image_data_uri": f"data:image/png;base64,{b64_img}",
                        "external_url": external_url,
                        "size": size,
                        "timestamp": timestamp,
                        "reachable": True,
                    }
        except Exception as exc:
            return {
                "provider": "qrserver_api",
                "source": "external_url_fallback",
                "image_data_uri": external_url,
                "external_url": external_url,
                "size": size,
                "timestamp": timestamp,
                "reachable": False,
                "note": f"Sunucu tarafı anlık HTTP çağrısı tamamlanamadı ({exc}); doğrudan harici QR URL'si sağlandı.",
            }

        return {
            "provider": "qrserver_api",
            "source": "external_url_fallback",
            "image_data_uri": external_url,
            "external_url": external_url,
            "size": size,
            "timestamp": timestamp,
            "reachable": False,
        }

    def check_health(self) -> Dict[str, Any]:
        sample = self.generate_qr("IU-ALUMNI-HEALTH-CHECK", size=120)
        return {
            "provider": "qrserver_api",
            "base_url": self.base_url,
            "configured": True,
            "reachable": sample.get("reachable", False),
            "source": sample.get("source"),
            "timestamp": sample.get("timestamp"),
            "message": (
                "Harici QR Server API erişilebilir ve canlı PNG üretiyor."
                if sample.get("reachable")
                else "Harici QR Server API yapılandırıldı (istemci tarafı URL fallback aktif)."
            ),
        }


def get_qr_provider() -> BaseQRProvider:
    return QRServerProvider(base_url=settings.qr_api_base_url)
