from pydantic import BaseModel, Field


class Command(BaseModel):
    revision: int = Field(ge=0)
    action: str = Field(min_length=1, max_length=64)
    name: str = Field(default="", max_length=32)
    goal: tuple[float, float] | None = None
    origin: str = "hunter"
    motive: str = "Вернуть близких"
