import logging

from aiogram import Router, F
from aiogram.types import CallbackQuery

from .. import db
from ..logic import phases
from ..utils import texts
from ._common import broadcast_result

logger = logging.getLogger(__name__)
router = Router()


@router.callback_query(F.data.startswith("vote:"))
async def cb_vote(cb: CallbackQuery):
    game = db.get_user_game(cb.from_user.id)
    if game is None:
        await cb.answer("Игра не найдена")
        return
    if game.state != "voting":
        await cb.answer("Голосование уже неактуально")
        return

    try:
        target_id = int(cb.data.split(":", 1)[1])
    except (ValueError, IndexError):
        await cb.answer("Ошибка")
        return

    async with db.get_lock(game.code):
        accepted = phases.cast_vote(game, cb.from_user.id, target_id)
        alive = phases.alive_ids(game)
        all_voted = len(game.votes) >= len(alive)

    if not accepted:
        await cb.answer("Голос не учтён")
        return

    await cb.answer("Голос учтён ✅")
    try:
        await cb.edit_text(
            f"✅ Ты проголосовал против: "
            f"<b>{texts.esc(game.players[target_id].first_name)}</b>"
        )
    except Exception:
        pass

    if all_voted:
        result = phases.tally_votes(game)
        await broadcast_result(cb.bot, game, result)


@router.callback_query(F.data.startswith("elim:"))
async def cb_elim(cb: CallbackQuery):
    game = db.get_user_game(cb.from_user.id)
    if game is None:
        await cb.answer("Игра не найдена")
        return
    if game.host_id != cb.from_user.id:
        await cb.answer("Только ведущий")
        return
    if game.state != "tie":
        await cb.answer("Уже не актуально")
        return

    try:
        target_id = int(cb.data.split(":", 1)[1])
    except (ValueError, IndexError):
        await cb.answer("Ошибка")
        return

    async with db.get_lock(game.code):
        result = phases.handle_elim(game, target_id)

    if result["type"] == "invalid":
        await cb.answer("Нельзя исключить этого игрока")
        return

    await cb.answer("Игрок исключён")
    try:
        await cb.edit_text(
            f"❌ Исключён: <b>{texts.esc(game.players[target_id].first_name)}</b>"
        )
    except Exception:
        pass
    await broadcast_result(cb.bot, game, result)