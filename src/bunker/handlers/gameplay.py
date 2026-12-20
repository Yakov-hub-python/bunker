import logging

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.exceptions import TelegramForbiddenError
from aiogram.types import Message

from .. import db
from ..logic import lobby, phases
from ..utils import texts, kb
from ._common import broadcast_result

logger = logging.getLogger(__name__)
router = Router()


@router.message(Command("start_game"))
async def cmd_start_game(msg: Message):
    game = db.get_user_game(msg.from_user.id)
    if game is None:
        await msg.answer("Ты не в игре")
        return

    try:
        lobby.start_game(game, msg.from_user.id)
    except lobby.LobbyException as e:
        await msg.answer(f"❌ {e}")
        return

    failed = []
    for uid, player in game.players.items():
        try:
            await msg.bot.send_message(
                uid,
                f"🃏 <b>Твоя карта</b>\n\n{texts.format_cards(player.cards)}"
            )
        except TelegramForbiddenError:
            failed.append(player.first_name)

    await msg.answer(
        "🚀 <b>Игра началась!</b>\n"
        "Раунд 1. Дай слово: <code>/next</code>.\n"
        "Когда все высказались — <code>/vote</code>."
    )
    if failed:
        await msg.answer(
            f"⚠️ Не смог отправить карты: {', '.join(texts.esc(n) for n in failed)}.\n"
            f"Исключи их через /elim или /end_game."
        )


@router.message(Command("next"))
async def cmd_next(msg: Message):
    game = db.get_user_game(msg.from_user.id)
    if game is None or game.host_id != msg.from_user.id:
        return
    if game.state != "speaking":
        await msg.answer("Сейчас не этап выступлений")
        return

    nxt = phases.next_speaker(game)
    if nxt is None:
        await msg.answer("Нет живых игроков")
        return

    game.current_speaker = nxt
    p = game.players[nxt]
    mention = f"@{p.username}" if p.username else texts.esc(p.first_name)

    text = (
        f"🎤 Слово берёт: <b>{texts.esc(p.first_name)}</b> ({mention})\n"
        f"Раунд {game.round_num}"
    )
    for uid in phases.alive_ids(game):
        try:
            await msg.bot.send_message(uid, text)
        except TelegramForbiddenError:
            pass
    await msg.answer(f"✅ Слово дано: {texts.esc(p.first_name)}")


@router.message(Command("vote"))
async def cmd_vote(msg: Message):
    game = db.get_user_game(msg.from_user.id)
    if game is None or game.host_id != msg.from_user.id:
        return
    if game.state != "speaking":
        await msg.answer("Голосование сейчас невозможно")
        return
    ids = phases.alive_ids(game)
    if len(ids) < 2:
        await msg.answer("Слишком мало живых игроков")
        return

    phases.start_voting(game)

    for voter_id in ids:
        try:
            await msg.bot.send_message(
                voter_id,
                f"🗳 <b>Голосование, раунд {game.round_num}</b>\n\nПротив кого?",
                reply_markup=kb.vote_kb(game, voter_id),
            )
        except TelegramForbiddenError:
            pass

    await msg.answer(
        f"🗳 Голосование запущено среди {len(ids)} игроков.\n"
        f"Результаты придут автоматически (или /tally)."
    )


@router.message(Command("tally"))
async def cmd_tally(msg: Message):
    game = db.get_user_game(msg.from_user.id)
    if game is None or game.host_id != msg.from_user.id:
        return
    if game.state != "voting":
        await msg.answer("Сейчас не голосование")
        return

    result = phases.tally_votes(game)
    await broadcast_result(msg.bot, game, result)
    await msg.answer("Результаты подведены")


@router.message(Command("elim"))
async def cmd_elim(msg: Message, command: CommandObject):
    game = db.get_user_game(msg.from_user.id)
    if game is None or game.host_id != msg.from_user.id:
        return
    if game.state not in ("tie", "speaking"):
        await msg.answer("Сейчас нельзя исключать игроков")
        return

    arg = (command.args or "").strip().lstrip("@").lower()
    if not arg:
        await msg.answer("Использование: <code>/elim @username</code>")
        return

    target = None
    for uid, p in game.players.items():
        if p.username and p.username.lower() == arg:
            target = uid
            break
    if target is None:
        await msg.answer("Игрок с таким username не найден в этой игре")
        return

    async with db.get_lock(game.code):
        result = phases.handle_elim(game, target)

    if result["type"] == "invalid":
        await msg.answer("Этого игрока нельзя исключить")
        return

    await broadcast_result(msg.bot, game, result)
    await msg.answer("Игрок исключён")