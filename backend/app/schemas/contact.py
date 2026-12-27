from pydantic import BaseModel, EmailStr, Field, field_validator
from datetime import datetime


class ContactCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    subject: str = Field(min_length=2, max_length=200)
    message: str = Field(min_length=10, max_length=5000)

    @field_validator("name", "subject", mode="before")
    @classmethod
    def reject_header_newlines(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        value = value.strip()
        if "\r" in value or "\n" in value:
            raise ValueError("Field cannot contain newlines.")
        return value

    @field_validator("message", mode="before")
    @classmethod
    def strip_message(cls, value: object) -> object:
        if not isinstance(value, str):
            return value
        return value.strip()


class ContactResponse(ContactCreate):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True