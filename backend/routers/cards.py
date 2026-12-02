from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from dependencies import get_current_user
from models import User
from services.card_service import digital_card_service

router = APIRouter(prefix="/cards", tags=["Digital Member Card & QR (Out Service)"])


@router.get("/me")
def get_my_digital_card(current_user: User = Depends(get_current_user)):
    """Oturum açmış kullanıcının Dijital Mensup Kartı ve harici QR servisi çıktısını döner."""
    return digital_card_service.build_digital_card(current_user)


@router.get("/verify/{verification_code}")
def verify_digital_card(verification_code: str, db: Session = Depends(get_db)):
    """QR kod veya sicil doğrulama kodu ile herkese açık mensup kartı doğrulama uç noktası."""
    return digital_card_service.verify_card_code(verification_code, db)
