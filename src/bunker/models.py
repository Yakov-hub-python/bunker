from __future__ import annotations

from pydantic import BaseModel, Field


class Player(BaseModel):
    user_id: int
    username: str = ''
    first_name: str = ''
    cards: dict[str, str] = Field(default_factory=dict)
    eliminated: bool = False


class Game(BaseModel):
    code: str
    host_id: int
    host_name: str
    players: dict[int, Player] = Field(default_factory=dict)
    state: str = 'lobby'          # lobby | speaking | voting | tie | ended
    round_num: int = 1
    current_speaker: int | None = None
    votes: dict[int, int] = Field(default_factory=dict)