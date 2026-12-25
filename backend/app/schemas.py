from pydantic import BaseModel, Field
from typing import Optional, List, Any


class RegisterRequest(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=200)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=200)


class GenerateRequest(BaseModel):
    model_config = {'populate_by_name': True}
    language: str
    description: str = Field(min_length=1, max_length=20000)
    schema_text: Optional[str] = Field(default=None, alias="schema")


class ExplainRequest(BaseModel):
    code: str = Field(min_length=1)
    language: str
    style: str = "beginner"


class CorrectRequest(BaseModel):
    model_config = {'populate_by_name': True}
    code: str = Field(min_length=1)
    language: str
    error_message: Optional[str] = None
    schema_text: Optional[str] = Field(default=None, alias="schema")


class OptimizeRequest(BaseModel):
    model_config = {'populate_by_name': True}
    code: str = Field(min_length=1)
    language: str
    schema_text: Optional[str] = Field(default=None, alias="schema")


class ValidateRequest(BaseModel):
    code: str = ""
    language: str


class SafetyRequest(BaseModel):
    code: str = ""
    language: str


class ConvertRequest(BaseModel):
    sql: str = ""
    source_language: str
    target_language: str


class TestGenRequest(BaseModel):
    code: str = Field(min_length=1)
    language: str
    framework: str = "pytest"


class FollowupRequest(BaseModel):
    code: str = Field(min_length=1)
    language: str
    instruction: str = Field(min_length=1, max_length=20000)


class FavouriteRequest(BaseModel):
    title: str
    language: str
    code: str
    prompt: Optional[str] = None


class SettingsRequest(BaseModel):
    history_enabled: Optional[bool] = None
    theme: Optional[str] = None
    explanation_style: Optional[str] = None
