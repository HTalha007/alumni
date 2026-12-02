import secrets
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from config import settings
from models import (
    User,
    JobPosting,
    Application,
    PasswordResetToken,
    UserRegister,
    UserLogin,
    TokenResponse,
    UserResponse,
    UserProfileUpdate,
    ForgotPasswordRequest,
    ResetPasswordRequest,
)
from security import hash_password, verify_password, create_access_token
from dependencies import get_current_user
from services.mail_service import mail_service

router = APIRouter(prefix="/auth", tags=["Authentication & Profile"])

@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_user(user_in: UserRegister, db: Session = Depends(get_db)):
    email_clean = user_in.email.strip().lower()

    # E-posta mükerrerlik kontrolü
    existing_user = db.query(User).filter(User.email == email_clean).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bu e-posta adresi ile kayıtlı bir kullanıcı zaten mevcut."
        )

    # Rol atama denetimi: Varsayılan alumni, kayıt ekranında student veya alumni seçilebilir.
    # admin rolü güvenlik sebebiyle halka açık kayıt ekranından verilemez
    safe_role = "student" if user_in.role == "student" else "alumni"

    hashed_pw = hash_password(user_in.password)

    new_user = User(
        name=user_in.name.strip(),
        email=email_clean,
        hashed_password=hashed_pw,
        department=user_in.department.strip(),
        graduation_year=str(user_in.graduation_year),
        title=user_in.title.strip() if user_in.title else ("Öğrenci" if safe_role == "student" else "Mezun"),
        role=safe_role,
        is_active=True
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # Yeni kullanıcıya MailService -> Provider üzerinden Hoş Geldiniz e-postası gönder
    try:
        mail_service.send_welcome_email(
            user_name=new_user.name,
            user_email=new_user.email,
            role=new_user.role,
            department=new_user.department or "İstanbul Üniversitesi",
            login_url=f"{settings.frontend_base_url}/login",
        )
    except Exception as mail_err:
        # E-posta hatası kullanıcı kaydını engellemez, loglanır
        print(f"[MAIL WARNING] Hoş geldiniz e-postası gönderilemedi ({new_user.email}): {mail_err}")

    # JWT Access Token üret
    access_token = create_access_token(data={
        "sub": str(new_user.id),
        "email": new_user.email,
        "role": new_user.role,
        "name": new_user.name
    })

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": new_user
    }


@router.post("/login", response_model=TokenResponse)
def login_user(login_in: UserLogin, db: Session = Depends(get_db)):
    email_clean = login_in.email.strip().lower()
    user = db.query(User).filter(User.email == email_clean).first()

    if not user or not user.hashed_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Geçersiz e-posta adresi veya parola."
        )

    if not verify_password(login_in.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Geçersiz e-posta adresi veya parola."
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Hesabınız askıya alınmıştır. Lütfen Rektörlük ile iletişime geçiniz."
        )

    access_token = create_access_token(data={
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
        "name": user.name
    })

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user
    }


@router.get("/me", response_model=UserResponse)
def get_current_user_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("/me", response_model=UserResponse)
def update_current_user_profile(
    profile_in: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if profile_in.name is not None:
        current_user.name = profile_in.name.strip()
    if profile_in.department is not None:
        current_user.department = profile_in.department.strip()
    if profile_in.graduation_year is not None:
        current_user.graduation_year = str(profile_in.graduation_year)
    if profile_in.title is not None:
        current_user.title = profile_in.title.strip()

    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/my/applications")
def get_my_applications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    apps = db.query(Application).filter(Application.applicant_id == current_user.id).all()
    result = []
    for app in apps:
        job = db.query(JobPosting).filter(JobPosting.id == app.job_posting_id).first()
        result.append({
            "id": app.id,
            "job_posting_id": app.job_posting_id,
            "job_title": job.title if job else "Silinmiş İlan",
            "job_company": job.description.split('\n')[0] if job and job.description else "",
            "cover_letter": app.cover_letter
        })
    return result


@router.get("/my/postings")
def get_my_job_postings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    postings = db.query(JobPosting).filter(JobPosting.author_id == current_user.id).all()
    result = []
    for post in postings:
        apps = db.query(Application).filter(Application.job_posting_id == post.id).all()
        app_list = []
        for a in apps:
            applicant = db.query(User).filter(User.id == a.applicant_id).first()
            app_list.append({
                "id": a.id,
                "applicant_id": a.applicant_id,
                "applicant_name": applicant.name if applicant else "Bilinmeyen Kullanıcı",
                "applicant_department": applicant.department if applicant else "",
                "cover_letter": a.cover_letter
            })
        result.append({
            "id": post.id,
            "title": post.title,
            "description": post.description,
            "application_count": len(apps),
            "applications": app_list
        })
    return result


@router.post("/forgot-password")
def request_password_reset(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db),
):
    email_clean = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email_clean).first()

    generic_message = (
        "Eğer bu e-posta adresi sistemimizde kayıtlıysa, "
        "parola sıfırlama bağlantısı ve doğrulama kodu gönderilmiştir."
    )

    if not user or not user.is_active:
        return {
            "status": "success",
            "message": generic_message,
            "provider": mail_service.get_provider_status().get("provider"),
        }

    # Kullanıcının önceki kullanılmamış sıfırlama kodlarını geçersiz kıl
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.is_used == False,
    ).update({"is_used": True})

    reset_token = secrets.token_urlsafe(24)
    expires_minutes = 30
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)

    token_record = PasswordResetToken(
        user_id=user.id,
        token=reset_token,
        expires_at=expires_at,
        is_used=False,
    )
    db.add(token_record)
    db.commit()

    reset_url = f"{settings.frontend_base_url}/reset-password?token={reset_token}"

    try:
        mail_result = mail_service.send_password_reset_email(
            user_name=user.name,
            user_email=user.email,
            reset_token=reset_token,
            reset_url=reset_url,
            expires_minutes=expires_minutes,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Parola sıfırlama e-postası gönderilemedi: {str(exc)}",
        )

    return {
        "status": "success",
        "message": generic_message,
        "provider": mail_result.get("provider"),
        "detail": mail_result.get("detail"),
    }


@router.post("/reset-password")
def reset_password_with_token(
    payload: ResetPasswordRequest,
    db: Session = Depends(get_db),
):
    token_clean = payload.token.strip()
    if not token_clean:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Geçerli bir parola sıfırlama kodu giriniz.",
        )

    if len(payload.new_password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Yeni parola en az 6 karakterden oluşmalıdır.",
        )

    record = (
        db.query(PasswordResetToken)
        .filter(
            PasswordResetToken.token == token_clean,
            PasswordResetToken.is_used == False,
        )
        .first()
    )

    if not record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Parola sıfırlama kodu geçersiz veya daha önce kullanılmış.",
        )

    expires_at = record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if datetime.now(timezone.utc) > expires_at:
        record.is_used = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Parola sıfırlama kodunun süresi dolmuştur. Lütfen yeni bir talep oluşturun.",
        )

    user = db.query(User).filter(User.id == record.user_id).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hesap bulunamadı veya aktif değil.",
        )

    user.hashed_password = hash_password(payload.new_password)
    record.is_used = True
    db.commit()

    return {
        "status": "success",
        "message": "Parolanız başarıyla güncellendi. Yeni parolanız ile giriş yapabilirsiniz.",
    }
