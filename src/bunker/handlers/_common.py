import logging

from aiogram.exceptions import TelegramForbiddenError
from aiogram.types import Message

from ..logic import lobby, phases
from ..utils import texts, kb

logger = logging.getLogger(__name__)


async def do_join(msg: Message, code: str) -> None:
    """Общий обработчик присоединения — используется в /join и в deep-link."""
    code = code.strip().upper()
    if not code:
        await msg.answer("Использование: <code>/join КОД</code>")
        return

    u = msg.from_user
    try:
        game = await lobby.join_game(code, u.id, u.username or "", u.first_name)
    except lobby.LobbyException as e:
        await msg.answer(f"❌ {e}")
        return

    await msg.answer(
        f"✅ Ты в игре <b>{game.code}</b>!\n"
        f"Игроков: {len(game.players)}\n"
        f"Ждём старта от ведущего."
    )
    try:
        await msg.bot.send_message(
            game.host_id,
            f"👤 Присоединился: <b>{texts.esc(u.first_name)}</b>\n"
            f"Всего игроков: {len(game.players)}"
        )
    except TelegramForbiddenError:
        logger.warning(f"Хост {game.host_id} недоступен")


async def broadcast_result(bot, game, result: dict) -> None:
    """Рассылает результат голосования/исключения всем заинтересованным."""
    rtype = result["type"]

    if rtype == "no_votes":
        text = "Никто не проголосовал 🤷 Возвращаемся к выступлениям."
        for uid in phases.alive_ids(game) + [game.host_id]:
            try:
                await bot.send_message(uid, text)
            except TelegramForbiddenError:
                pass
        return

    if rtype == "tie":
        tied = result["tied_ids"]
        names = ", ".join(texts.esc(game.players[t].first_name) for t in tied)
        text = f"⚠️ <b>Ничья!</b> Голоса: {names}\nВедущий выбирает, кого исключить."
        for uid in phases.alive_ids(game):
            try:
                await bot.send_message(uid, text)
            except TelegramForbiddenError:
                pass
        try:
            await bot.send_message(
                game.host_id, text, reply_markup=kb.tie_kb(game, tied)
            )
        except TelegramForbiddenError:
            pass
        return

    if rtype == "eliminated":
        loser = game.players[result["eliminated_id"]]
        text = f"❌ Исключён: <b>{texts.esc(loser.first_name)}</b>"

        if result.get("game_over"):
            winners = result["winners"]
            names = ", ".join(texts.esc(game.players[w].first_name) for w in winners)
            text += f"\n\n🏆 <b>Победители:</b> {names}\n"
            for w in winners:
                wp = game.players[w]
                text += f"\n<b>{texts.esc(wp.first_name)}</b>:\n{texts.format_cards(wp.cards)}\n"
        else:
            text += f"\nРаунд {result['round_num']}."

        recipients = set(phases.alive_ids(game)) | {game.host_id, loser.user_id}
        for uid in recipients:
            try:
                await bot.send_message(uid, text)
            except TelegramForbiddenError:
                pass
        return