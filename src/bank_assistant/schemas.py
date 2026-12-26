from typing import Literal

from pydantic import BaseModel, Field


class TicketRequest(BaseModel, extra="forbid"):
    """Modelin belirleyebileceği tek alan kart sorununun türüdür."""

    issue: Literal["card_not_working", "atm_retained"] = Field(
        description="Kart çalışmıyorsa card_not_working, ATM kartı yuttuysa atm_retained."
    )
