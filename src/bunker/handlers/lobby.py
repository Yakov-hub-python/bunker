import logging

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.exceptions import TelegramForbiddenError
from aiogram.types import Message

from .. import db
from ..logic import lobby
from ..utils import texts
from ._common import do_join

logger = logging.getLogger(__name__)
router = Router()


@router.message(Command("newgame"))
async def cmd_newgame(msg: Message):
    u = msg.from_user
    try:
        game = lobby.create_game(u.id, u.username or "", u.first_name)
    except lobby.LobbyException as e:
        await msg.answer(f"❌ {e}")
        return

    me = await msg.bot.me()
    invite = f"https://t.me/{me.username}?start=JOIN{game.code}"
    await msg.answer(
        f"🎮 <b>Игра создана!</b>\n\n"
        f"Код: <code>{game.code}</code>\n"
        f"Ссылка-приглашение: {invite}\n\n"
        f"Игроки входят: <code>/join {game.code}</code>\n"
        f"Когда все в сборе — <code>/start_game</code>."
    )


@router.message(Command("join"))
async def cmd_join(msg: Message, command: CommandObject):
    code = (command.args or "").strip()
    await do_join(msg, code)


@router.message(Command("players"))
async def cmd_players(msg: Message):
    game = db.get_user_game(msg.from_user.id)
    if game is None:
        await msg.answer("Ты не в игре")
        return

    text = f"👥 <b>Игроки игры {game.code}</b> (раунд {game.round_num}):\n\n"
    for i, p in enumerate(game.players.values(), 1):
        status = "❌ выбыл" if p.eliminated else "✅ в игре"
        host = " 👑" if p.user_id == game.host_id else ""
        text += f"{i}. {texts.esc(p.first_name)}{host} — {status}\n"
    await msg.answer(text)


@router.message(Command("leave"))
async def cmd_leave(msg: Message):
    game = db.get_user_game(msg.from_user.id)
    if game is None:
        await msg.answer("Ты не в игре")
        return
    if game.host_id == msg.from_user.id:
        await msg.answer("Ведущий не может выйти. Используй /end_game.")
        return
    if game.state != "lobby":
        await msg.answer("Нельзя выйти во время игры")
        return

    async with db.get_lock(game.code):
        game.players.pop(msg.from_user.id, None)
        db.unbind_user(msg.from_user.id)

    await msg.answer("Ты вышел из лобби")
    try:
        await msg.bot.send_message(
            game.host_id,
            f"👋 <b>{texts.esc(msg.from_user.first_name)}</b> покинул лобби"
        )
    except TelegramForbiddenError:
        logger.warning(f"Хост {game.host_id} недоступен")


@router.message(Command("end_game"))
async def cmd_end_game(msg: Message):
    game = db.get_user_game(msg.from_user.id)
    if game is None:
        await msg.answer("Ты не в игре")
        return
    if game.host_id != msg.from_user.id:
        await msg.answer("Только ведущий может завершить игру")
        return

    text = "🏁 <b>Игра завершена ведущим.</b>"
    for uid in list(game.players.keys()):
        try:
            await msg.bot.send_message(uid, text)
        except TelegramForbiddenError:
            pass
    db.remove_game(game.code)
    await msg.answer("Игра завершена")