from __future__ import annotations

import asyncio
import secrets
import string

from .models import Game

_games: dict[str, Game] = {}
_by_user: dict[int, str] = {}
_locks: dict[str, asyncio.Lock] = {}

_CODE_ALPHABET = string.ascii_uppercase + string.digits
_CODE_LENGTH = 6


def generate_code() -> str:
    while True:
        code = ''.join(secrets.choice(_CODE_ALPHABET) for _ in range(_CODE_LENGTH))
        if code not in _games:
            return code


def get_lock(code: str) -> asyncio.Lock:
    lock = _locks.get(code)
    if lock is None:
        lock = asyncio.Lock()
        _locks[code] = lock
    return lock


def add_game(game: Game) -> None:
    _games[game.code] = game
    for uid in game.players:
        _by_user[uid] = game.code


def get_game(code: str) -> Game | None:
    return _games.get(code.upper())


def get_user_game(user_id: int) -> Game | None:
    code = _by_user.get(user_id)
    if code is None:
        return None
    return _games.get(code)


def remove_game(code: str) -> None:
    game = _games.pop(code.upper(), None)
    if game is None:
        return
    for uid in game.players:
        if _by_user.get(uid) == code:
            _by_user.pop(uid, None)
    _locks.pop(code, None)

def bind_user(user_id: int, code: str) -> None:
    '''Привязать игрока к игре. Использовать при /join под локом.'''
    _by_user[user_id] = code

def unbind_user(user_id: int) -> None:
    _by_user.pop(user_id, None)