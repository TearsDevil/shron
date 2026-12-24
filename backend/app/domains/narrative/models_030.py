from pydantic import BaseModel, Field, FiniteFloat


class Command(BaseModel):
    revision: int = Field(ge=0)
    action: str = Field(min_length=1, max_length=64)
    name: str = Field(default="", max_length=32)
    goal: tuple[FiniteFloat, FiniteFloat] | None = None
    origin: str = "hunter"
    motive: str = "Вернуть близких"
    floorQuote: str | None = Field(default=None, pattern=r"^[a-f0-9]{32}$")
    floorDebitConfirm: str | None = Field(default=None, pattern=r"^(shared|[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12})$")
