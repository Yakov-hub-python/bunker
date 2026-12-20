from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def vote_kb(game, voter_id: int) -> InlineKeyboardMarkup:
    """Кнопки голосования: все живые, кроме самого голосующего."""
    buttons = []
    for uid, p in game.players.items():
        if p.eliminated or uid == voter_id:
            continue
        buttons.append([InlineKeyboardButton(
            text=p.first_name,
            callback_data=f"vote:{uid}",
        )])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def tie_kb(game, tied_ids: list[int]) -> InlineKeyboardMarkup:
    """Кнопки для хоста при ничьей: выбрать, кого исключить."""
    buttons = []
    for uid in tied_ids:
        p = game.players[uid]
        buttons.append([InlineKeyboardButton(
            text=p.first_name,
            callback_data=f"elim:{uid}",
        )])
    return InlineKeyboardMarkup(inline_keyboard=buttons)