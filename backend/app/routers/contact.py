import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.email import EmailDeliveryError, send_contact_email
from app.core.database import get_db
from app.models.contact import ContactMessage
from app.schemas.contact import ContactCreate, ContactResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/contact", tags=["Contact"])


@router.post("/", response_model=ContactResponse, status_code=status.HTTP_201_CREATED)
def create_contact_message(payload: ContactCreate, db: Session = Depends(get_db)):
    submitted_at = datetime.now(timezone.utc)
    try:
        send_contact_email(
            name=payload.name,
            email=str(payload.email),
            subject=payload.subject,
            message=payload.message,
            submitted_at=submitted_at,
        )
    except EmailDeliveryError as exc:
        logger.error("Portfolio contact email delivery failed.")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to deliver your message right now. Please try again later.",
        ) from exc

    new_message = ContactMessage(
        name=payload.name,
        email=str(payload.email),
        subject=payload.subject,
        message=payload.message
    )
    db.add(new_message)
    db.commit()
    db.refresh(new_message)
    return new_message