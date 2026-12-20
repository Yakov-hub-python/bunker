import random

from ..config import AGE_MAX, AGE_MIN, CARD_POOLS
from ..models import Player

SPECIAL_CHANCE = 0.6


def generate_age() -> int:
    return random.randint(AGE_MIN, AGE_MAX)


def deal_cards(players: list[Player]) -> None:
    '''
    Раздаёт карты всем игрокам. Мутирует player.cards на месте.
    '''
    n = len(players)
    if n == 0:
        return

    for player in players:
        player.cards.clear()

    for category, original_pool in CARD_POOLS.items():
        pool = list(original_pool)  # копия, чтобы не мутировать config

        if category == 'special':
            random.shuffle(pool)
            idx = 0
            for player in players:
                if random.random() < SPECIAL_CHANCE:
                    player.cards['special'] = pool[idx]
                    idx += 1
            continue

        random.shuffle(pool)
        for i in range(n):
            players[i].cards[category] = pool[i]

    for player in players:
        player.cards['age'] = str(generate_age())