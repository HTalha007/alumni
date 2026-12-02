import hashlib
import hmac
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

from config import settings
from models import User
from security import JWT_SECRET_KEY
from providers.qr_provider import BaseQRProvider, get_qr_provider


class DigitalCardService:
    """
    [Controller] -> Service -> Provider akışında İstanbul Üniversitesi Dijital Mensup Kartı
    imzalama, QR üretimi ve sicil doğrulama iş mantığını yöneten Service katmanı.
    """

    def __init__(self, provider: Optional[BaseQRProvider] = None):
        self._explicit_provider = provider

    @property
    def provider(self) -> BaseQRProvider:
        if self._explicit_provider is not None:
            return self._explicit_provider
        return get_qr_provider()

    def _compute_signature(self, user_id: int, email: str) -> str:
        raw = f"IU-ALUMNI-CARD:{user_id}:{(email or '').strip().lower()}".encode("utf-8")
        digest = hmac.new(JWT_SECRET_KEY.encode("utf-8"), raw, hashlib.sha256).hexdigest()
        return digest[:10].upper()

    def generate_verification_code(self, user: User) -> str:
        sig = self._compute_signature(user.id, user.email or "")
        return f"IU-1453-{user.id:04d}-{sig}"

    def build_digital_card(self, user: User) -> Dict[str, Any]:
        verification_code = self.generate_verification_code(user)
        verify_url = f"http://127.0.0.1:8000/api/cards/verify/{verification_code}"
        qr_payload = (
            f"Istanbul Universitesi Mensup Karti | "
            f"Sicil: {verification_code} | "
            f"Ad: {user.name} | "
            f"Dogrulama: {verify_url}"
        )
        qr_result = self.provider.generate_qr(payload_text=qr_payload, size=220)

        role_labels = {
            "admin": "Yönetici / Rektörlük Koordinatörlüğü",
            "alumni": "Doğrulanmış Mezun (Alumni)",
            "student": "Aktif Öğrenci (Student)",
        }

        return {
            "institution": "İstanbul Üniversitesi",
            "founded": 1453,
            "verification_code": verification_code,
            "verify_url": verify_url,
            "member": {
                "id": user.id,
                "name": user.name,
                "email": user.email,
                "department": user.department or "Belirtilmedi",
                "graduation_year": user.graduation_year or "-",
                "title": user.title or "Mensup",
                "role": user.role,
                "role_label": role_labels.get(user.role, user.role),
                "is_active": user.is_active,
            },
            "qr": qr_result,
        }

    def verify_card_code(self, verification_code: str, db: Session) -> Dict[str, Any]:
        code_clean = verification_code.strip().upper()
        parts = code_clean.split("-")
        if len(parts) != 4 or parts[0] != "IU" or parts[1] != "1453":
            return {
                "valid": False,
                "verification_code": code_clean,
                "reason": "Geçersiz sicil doğrulama kodu biçimi.",
            }

        try:
            user_id = int(parts[2])
        except ValueError:
            return {
                "valid": False,
                "verification_code": code_clean,
                "reason": "Sicil numarası çözümlenemedi.",
            }

        provided_sig = parts[3]
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {
                "valid": False,
                "verification_code": code_clean,
                "reason": "Bu sicil numarasına ait kayıtlı mensup bulunamadı.",
            }

        expected_sig = self._compute_signature(user.id, user.email or "")
        if not hmac.compare_digest(provided_sig, expected_sig):
            return {
                "valid": False,
                "verification_code": code_clean,
                "reason": "Dijital kart imzası doğrulanamadı.",
            }

        return {
            "valid": bool(user.is_active),
            "verification_code": code_clean,
            "status": "Doğrulanmış Aktif Mensup" if user.is_active else "Askıya Alınmış Hesap",
            "member": {
                "id": user.id,
                "name": user.name,
                "department": user.department,
                "graduation_year": user.graduation_year,
                "title": user.title,
                "role": user.role,
                "is_active": user.is_active,
            },
        }

    def get_provider_status(self) -> Dict[str, Any]:
        return {
            "provider": "qrserver_api",
            "configured": True,
            "base_url": settings.qr_api_base_url,
            "message": "Harici QR Server API (API key gerektirmez) aktif.",
        }

    def test_provider_connection(self, sample_text: str = "IU-ALUMNI-ADMIN-TEST") -> Dict[str, Any]:
        return self.provider.generate_qr(payload_text=sample_text, size=160)


digital_card_service = DigitalCardService()
