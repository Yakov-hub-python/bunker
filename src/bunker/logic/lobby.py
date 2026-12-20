from ..config import MAX_PLAYERS, MIN_PLAYERS
from ..models import Game, Player
from .. import db
from . import cards


class LobbyException(Exception):
    '''Базовый класс для всех исключений, связанных с лобби.'''


def create_game(user_id: int, username: str, first_name: str) -> Game:
    if db.get_user_game(user_id) is not None:
        raise LobbyException('Вы уже в игре!')

    code = db.generate_code()
    game = Game(
        code=code,
        host_id=user_id,
        host_name=first_name,
    )

    game.players[user_id] = Player(
        user_id=user_id,
        username=username or '',
        first_name=first_name,
    )
    db.add_game(game)

    return game


async def join_game(code: str, user_id: int, username: str, first_name: str) -> Game:
    game = db.get_game(code)
    if game is None:
        raise LobbyException('Игра не найдена')
    if game.state != 'lobby':
        raise LobbyException('Игра уже началась')
    if len(game.players) >= MAX_PLAYERS:
        raise LobbyException('Лобби заполнено')
    if db.get_user_game(user_id) is not None:
        raise LobbyException('Ты уже в другой игре')
    if user_id in game.players:
        raise LobbyException('Ты уже в этой игре')

    async with db.get_lock(game.code):
        if user_id not in game.players:
            game.players[user_id] = Player(
                user_id=user_id,
                username=username or '',
                first_name=first_name,
            )
            db.bind_user(user_id=user_id, code=code)

    return game


def start_game(game: Game, user_id: int) -> None:
    if game.host_id != user_id:
        raise LobbyException('Только ведущий может начать игру')
    if game.state != 'lobby':
        raise LobbyException('Игра уже началась')
    if len(game.players) < MIN_PLAYERS:
        raise LobbyException(f'Нужно минимум {MIN_PLAYERS} игрока')

    cards.deal_cards(list(game.players.values()))
    game.state = 'speaking'
    game.round_num = 1
    game.current_speaker = None