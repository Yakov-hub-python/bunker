import html

CARD_LABELS = {
    'profession': '👷 Профессия',
    'age': '🎂 Возраст',
    'health': '❤️ Здоровье',
    'skill': '🛠 Навык',
    'hobby': '🎯 Хобби',
    'phobia': '😱 Фобия',
    'trait': '🧠 Характер',
    'baggage': '🎒 Багаж',
    'special': '❗ Особое',
}

CARD_ORDER = tuple(CARD_LABELS.keys())

HELP_TEXT = (
    "🏚 <b>Бот-организатор «Бункер»</b>\n\n"
    "<b>Ведущему:</b>\n"
    "/newgame — создать игру\n"
    "/start_game — начать и раздать карты\n"
    "/next — дать слово следующему\n"
    "/vote — запустить голосование\n"
    "/tally — подвести итоги досрочно\n"
    "/elim @username — исключить игрока\n"
    "/end_game — завершить игру\n\n"
    "<b>Игрокам:</b>\n"
    "/join КОД — войти в игру\n"
    "/players — список игроков\n"
    "/leave — выйти из лобби\n\n"
    "<b>Победа:</b> последние 2 выживших 🏆"
)


def esc(s) -> str:
    """Экранирует текст для HTML-режима Telegram."""
    return html.escape(str(s))


def format_cards(cards: dict[str, str]) -> str:
    '''Форматирует карты в HTML-строку для Telegram (parse_mode=HTML).'''
    lines = []
    for category in CARD_ORDER:
        if category not in cards:
            continue
        label = CARD_LABELS[category]
        value = esc(cards[category])
        lines.append(f'{label}: <b>{value}</b>')
    for category, value in cards.items():
        if category in CARD_ORDER:
            continue
        label = CARD_LABELS.get(category, category.capitalize())
        lines.append(f'{label}: <b>{esc(value)}</b>')
    return '\n'.join(lines)