import uuid
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str | None = Field(None, max_length=100)
    phone_country_code: str | None = Field(None, pattern=r"^\+\d{1,4}$")
    phone_number: str | None = Field(None, pattern=r"^\d{6,15}$")
    accept_terms: bool
    marketing_opt_in: bool = False

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()

    @field_validator("first_name", "last_name")
    @classmethod
    def strip_names(cls, v):
        return v.strip() if v else v

    @field_validator("password")
    @classmethod
    def strong_password(cls, v: str) -> str:
        if len(v.encode()) > 72:
            raise ValueError("Password too long (max 72 bytes)")   # bcrypt limit
        if not any(c.isdigit() for c in v) or not any(c.isalpha() for c in v):
            raise ValueError("Password must contain letters and numbers")
        return v

    @model_validator(mode="after")
    def check_rules(self):
        if (self.phone_number is None) != (self.phone_country_code is None):
            raise ValueError("phone_number and phone_country_code must be sent together")  # mirrors chk_phone_pair
        if not self.accept_terms:
            raise ValueError("You must accept the terms and privacy policy")
        return self

class ResendVerificationRequest(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower()

class UserResponse(BaseModel):
    id: uuid.UUID
    email: EmailStr
    first_name: str
    last_name: str | None
    phone_country_code: str | None
    phone_number: str | None
    role: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}