from ..models import Game
from collections import Counter
from .. import db

def alive_ids(game: Game) -> list[int]:
    return [uid for uid, p in game.players.items() if not p.eliminated]


def next_speaker(game: Game) -> int | None:
    alive = alive_ids(game)

    if not alive:
        return None
    if game.current_speaker is None:
        return alive[0]
    if game.current_speaker in alive:
        return alive[(alive.index(game.current_speaker) + 1) % len(alive)]
    return alive[0]


def start_voting(game: Game) -> None:
    game.votes.clear()
    game.state = 'voting'


def cast_vote(game: Game, voter_id: int, target_id: int) -> bool:
    if game.state != 'voting':
        return False
    if voter_id in game.votes:
        return False
    if target_id not in alive_ids(game):
        return False
    if target_id == voter_id:
        return False
    if voter_id not in alive_ids(game): 
        return False
    
    game.votes[voter_id] = target_id
    return True


def _apply_elimination(game: Game, target_id: int) -> dict:
    game.players[target_id].eliminated = True
    game.votes.clear()
    alive = alive_ids(game)

    if len(alive) <= 2:
        end_game_by_win(game)
        return {
            'type': 'eliminated',
            'eliminated_id': target_id,
            'winners': alive,
            'game_over': True,
        }

    game.round_num += 1
    game.state = 'speaking'
    game.current_speaker = None
    return {
        'type': 'eliminated',
        'eliminated_id': target_id,
        'round_num': game.round_num,
        'game_over': False,
    }


def tally_votes(game: Game) -> dict:
    if game.state != 'voting':
        return {'type': 'noop'}

    counts = Counter(game.votes.values())
    if not counts:
        game.state = 'speaking'
        game.current_speaker = None
        game.votes.clear()
        return {'type': 'no_votes'}

    sorted_counts = sorted(counts.items(), key=lambda x: -x[1])
    max_votes = sorted_counts[0][1]
    top = [t for t, c in sorted_counts if c == max_votes]

    if len(top) > 1:
        game.state = 'tie'
        return {'type': 'tie', 'tied_ids': top, 'round_num': game.round_num}

    return _apply_elimination(game, top[0])


def end_game_by_win(game: Game) -> None:
    game.state = 'ended'
    db.remove_game(game.code)


def handle_elim(game: Game, target_id: int) -> dict:
    if game.state not in ('tie', 'speaking'):
        return {'type': 'invalid'}
    if target_id not in game.players or game.players[target_id].eliminated:
        return {'type': 'invalid'}
    return _apply_elimination(game, target_id)