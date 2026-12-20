from aiogram import Router
from aiogram.filters import Command, CommandStart, CommandObject
from aiogram.types import Message

from ..utils.texts import HELP_TEXT
from ._common import do_join

router = Router()


@router.message(CommandStart())
async def cmd_start(msg: Message, command: CommandObject):
    if command.args and command.args.upper().startswith("JOIN"):
        code = command.args[4:].strip().upper()
        await do_join(msg, code)
        return
    await msg.answer(HELP_TEXT)


@router.message(Command("help"))
async def cmd_help(msg: Message):
    await msg.answer(HELP_TEXT)