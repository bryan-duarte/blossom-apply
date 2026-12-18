from pydantic import BaseModel, Field

EMAIL_MAX_CHARS = 254
PASSWORD_MAX_CHARS = 200


class SignInCommand(BaseModel):
    email: str = Field(max_length=EMAIL_MAX_CHARS)
    password: str = Field(max_length=PASSWORD_MAX_CHARS)


class DemoSession(BaseModel):
    token: str
    expires_at: int = Field(description="When the session ends, in Unix seconds.")
