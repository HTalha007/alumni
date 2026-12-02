from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from models import (
    User,
    JobPosting,
    Application,
    Announcement,
    UserResponse,
    UserRoleUpdate,
    TestMailRequest,
)
from dependencies import require_admin
from services.mail_service import mail_service
from services.card_service import digital_card_service
from typing import List

router = APIRouter(prefix="/admin", tags=["Admin Oversight & Management"])

@router.get("/stats")
def get_admin_dashboard_stats(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    total_users = db.query(User).count()
    total_alumni = db.query(User).filter(User.role == "alumni").count()
    total_students = db.query(User).filter(User.role == "student").count()
    total_admins = db.query(User).filter(User.role == "admin").count()
    total_jobs = db.query(JobPosting).count()
    total_apps = db.query(Application).count()
    total_announcements = db.query(Announcement).count()

    return {
        "total_users": total_users,
        "total_alumni": total_alumni,
        "total_students": total_students,
        "total_admins": total_admins,
        "total_jobs": total_jobs,
        "total_applications": total_apps,
        "total_announcements": total_announcements
    }


@router.get("/users", response_model=List[UserResponse])
def get_all_users_for_admin(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    return db.query(User).order_by(User.id.desc()).all()


@router.put("/users/{user_id}/role", response_model=UserResponse)
def update_user_role(
    user_id: int,
    role_in: UserRoleUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    valid_roles = ["admin", "alumni", "student"]
    if role_in.role not in valid_roles:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Geçersiz rol. Kabul edilen roller: {', '.join(valid_roles)}"
        )

    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="Kullanıcı bulunamadı.")

    # Kendi admin rolünü kaldırmayı engelle (kendini kilitlememe kuralı)
    if target_user.id == admin.id and role_in.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Kendi yöneticilik (Admin) rolünüzü kaldıramazsınız."
        )

    target_user.role = role_in.role
    db.commit()
    db.refresh(target_user)
    return target_user


@router.put("/users/{user_id}/status", response_model=UserResponse)
def toggle_user_active_status(
    user_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="Kullanıcı bulunamadı.")

    if target_user.id == admin.id:
        raise HTTPException(status_code=400, detail="Kendi hesabınızı askıya alamazsınız.")

    target_user.is_active = not target_user.is_active
    db.commit()
    db.refresh(target_user)
    return target_user


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user_by_admin(
    user_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    target_user = db.query(User).filter(User.id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="Kullanıcı bulunamadı.")

    if target_user.id == admin.id:
        raise HTTPException(status_code=400, detail="Kendi hesabınızı silemezsiniz.")

    db.delete(target_user)
    db.commit()
    return None


@router.delete("/jobs/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_job_by_admin(
    job_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    job = db.query(JobPosting).filter(JobPosting.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="İş ilanı bulunamadı.")

    db.delete(job)
    db.commit()
    return None


@router.delete("/announcements/{announcement_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_announcement_by_admin(
    announcement_id: int,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    ann = db.query(Announcement).filter(Announcement.id == announcement_id).first()
    if not ann:
        raise HTTPException(status_code=404, detail="Duyuru bulunamadı.")

    db.delete(ann)
    db.commit()
    return None


@router.get("/services/status")
def get_external_services_status(
    admin: User = Depends(require_admin),
):
    mail_status = mail_service.get_provider_status()
    qr_status = digital_card_service.get_provider_status()
    return {
        "architecture": "[Controller] -> Service -> Provider -> Out Services",
        "mailing": mail_status,
        "digital_card_qr": qr_status,
    }


@router.get("/qr/test")
def test_qr_external_service(
    admin: User = Depends(require_admin),
):
    result = digital_card_service.test_provider_connection(
        sample_text=f"Istanbul Universitesi Admin QR Test | Sicil #{admin.id}"
    )
    return {
        "status": "success",
        **result,
    }


@router.post("/mail/test")
def send_admin_test_email(
    payload: TestMailRequest,
    admin: User = Depends(require_admin),
):
    recipient = payload.to_email.strip()
    if not recipient or "@" not in recipient:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Geçerli bir alıcı e-posta adresi giriniz.",
        )

    try:
        result = mail_service.send_test_email(
            to_email=recipient,
            subject=(payload.subject or "").strip()
            or "İstanbul Üniversitesi Mezun Platformu — Mailtrap Test İletisi",
            message=(payload.message or "").strip()
            or "Yönetici paneli üzerinden gönderilen SMTP bağlantı doğrulama e-postasıdır.",
        )
        return {
            "status": "success",
            **result,
        }
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Mailtrap SMTP gönderimi başarısız oldu: {str(exc)}",
        )
