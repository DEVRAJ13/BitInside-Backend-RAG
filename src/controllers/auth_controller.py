import os
from datetime import datetime, timedelta, timezone
from fastapi import BackgroundTasks, HTTPException, status
from sqlalchemy import or_, and_, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from src.models.user_model import User
from src.models.email_token_model import EmailVerificationToken
from src.validators.user_validator import RegisterRequest
from src.utils.hash import hash_password
from src.utils.tokens import generate_token, hash_token
from src.utils.mailer import send_verification_email

TOKEN_TTL = timedelta(hours=int(os.getenv("VERIFY_TOKEN_TTL_HOURS", 24)))
RESEND_COOLDOWN = timedelta(seconds=60)


def _utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _issue_verification(user: User, db: Session, background_tasks: BackgroundTasks):
    """Invalidate old tokens, create a new one, email it after the response is sent."""
    now = _utc_now()
    db.execute(
        update(EmailVerificationToken)
        .where(EmailVerificationToken.user_id == user.id,
               EmailVerificationToken.used_at.is_(None))
        .values(used_at=now)
    )
    raw, hashed = generate_token()
    db.add(EmailVerificationToken(user_id=user.id, token_hash=hashed, expires_at=now + TOKEN_TTL))
    db.commit()

    # like firing a job without awaiting it: runs after the HTTP response
    background_tasks.add_task(send_verification_email, user.email, user.first_name, raw)


def register(data: RegisterRequest, db: Session, background_tasks: BackgroundTasks):
    # 1. Friendly duplicate check (only among non-deleted users)
    conditions = [User.email == data.email]
    if data.phone_number:
        conditions.append(and_(
            User.phone_country_code == data.phone_country_code,
            User.phone_number == data.phone_number,
        ))

    existing = db.query(User).filter(
        User.deleted_at.is_(None), or_(*conditions)
    ).first()

    if existing:
        field = "Email" if existing.email == data.email else "Phone number"
        raise HTTPException(status.HTTP_409_CONFLICT, f"{field} already registered")

    # 2. Insert
    now = _utc_now()
    user = User(
        email=data.email,
        phone_country_code=data.phone_country_code,
        phone_number=data.phone_number,
        password_hash=hash_password(data.password),
        auth_provider="local",
        first_name=data.first_name,
        last_name=data.last_name,
        marketing_opt_in=data.marketing_opt_in,
        terms_accepted_at=now,
        privacy_accepted_at=now,
    )
    db.add(user)

    try:
        db.commit()
    except IntegrityError as e:
        # 3. Race-safe fallback: two requests registering the same email at once
        db.rollback()
        code, msg = e.orig.args[0], str(e.orig.args[1])
        if code == 1062:   # duplicate key
            field = "Phone number" if "uq_users_phone" in msg else "Email"
            raise HTTPException(status.HTTP_409_CONFLICT, f"{field} already registered")
        if code == 3819:   # CHECK constraint failed
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Invalid data")
        raise

    db.refresh(user)   # loads DB defaults: role, status, created_at
    _issue_verification(user, db, background_tasks)
    return user


def verify_email(token: str, db: Session):
    now = _utc_now()
    record = db.query(EmailVerificationToken).filter(
        EmailVerificationToken.token_hash == hash_token(token)
    ).first()

    if not record or record.used_at is not None or record.expires_at < now:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired verification link")

    user = db.get(User, record.user_id)
    if not user or user.deleted_at is not None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid or expired verification link")

    record.used_at = now
    if user.email_verified_at is None:
        user.email_verified_at = now
    if user.status == "pending_verification":
        user.status = "active"
    db.commit()

    return {"message": "Email verified successfully. You can now log in."}


def resend_verification(email: str, db: Session, background_tasks: BackgroundTasks):
    # Same response whether or not the email exists, so attackers can't probe for accounts
    generic = {"message": "If that account exists and is unverified, a new link has been sent."}

    user = db.query(User).filter(
        User.email == email,
        User.deleted_at.is_(None),
        User.auth_provider == "local",
    ).first()
    if not user or user.email_verified_at is not None:
        return generic

    last = db.query(EmailVerificationToken).filter(
        EmailVerificationToken.user_id == user.id
    ).order_by(EmailVerificationToken.created_at.desc()).first()
    if last and last.created_at > _utc_now() - RESEND_COOLDOWN:
        return generic   # basic throttle: 1 email per minute

    _issue_verification(user, db, background_tasks)
    return generic