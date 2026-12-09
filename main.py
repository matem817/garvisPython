import logging
import sys
from datetime import timedelta

import aiogram
import asyncio
import datetime
import aiogram.types as aio_types
from aiogram import Router
from aiogram.filters import Command
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.fsm.context import FSMContext
from aiogram.types import ReplyKeyboardRemove
import launcher.settingParser as sP
from filepaths import LOGSFOLDER
from botScripts.classDataHandler import is_class_supported, get_user_class
from botScripts.orario import get_for_day
from botScripts.handlers import setClassHandler, classesForDayHandler
from botScripts.parserVariazioni import classevivaAPI,variazioni_orario

logging.basicConfig(level=logging.DEBUG,
                    format='%(asctime)s | %(filename)s | %(levelname)s: %(message)s',
                    handlers=[
                        logging.StreamHandler(sys.stdout),  # Log su stdout
                        logging.FileHandler(f"{LOGSFOLDER}/garvisLog{datetime.datetime.today()}.log", mode="a",
                                            encoding="utf-8")
                    ]
                    )

VERSION = "0.6.0beta"

botToken=sP.ReadSettings().token
if botToken is None:
    botToken=input("Enter bot token: ")
    sP.write_setting("token", botToken)
else:
    print("Bot Token is set in settings, to change it modify settings.json: \"token\": \"<YOUR TOKEN>\"")

clv_session = classevivaAPI.Session(sP.ReadSettings().clvusr, sP.ReadSettings().clvpsw)
mng_variazioni = variazioni_orario.ManageVariazioni(clv_session)
mng_variazioni.start()

session = AiohttpSession()
dispatcher = aiogram.Dispatcher()
baseRouter = Router()

dispatcher.include_routers(setClassHandler.router,classesForDayHandler.router, baseRouter)

async def has_class(message: aio_types.Message) -> bool:
    if get_user_class(message.chat.id) is None:
        await message.answer(
            f"Per poter eseguire questo comando devo prima conoscere la tua classe. :D\n"
            f"Fai /ic per impostarla. ^-^\n"
        )
        return False
    return True

def get_username(message_chat: aio_types.Chat) -> str:
    return message_chat.first_name or ""

@dispatcher.message(Command("cancel"))
async def cancel_prompt(message: aio_types.Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Ok tutto annullato! :D",
         reply_markup=ReplyKeyboardRemove()
    )

@baseRouter.message(Command("start"))
async def start_message(message: aio_types.Message) -> None:
    await message.answer(
        f"Ciao {message.chat.full_name}!\n"
        f"Io sono Garvis, un bot ideato e programmato da Cristian (@matem817)\n"
        f"Nasco dall'esigenza di avere uno strumento che mi dicesse l'orario "
        f"di scuola senza stare a cercare nelle grandi tabelle che la scuola"
        f"ci mostra\n"
        f"Per conoscere tutte le mie funzioni esegui /help\n"
    )

@baseRouter.message(Command("help"))
async def help_message(message: aio_types.Message) -> None:
    await message.answer(
        f"Ciao {message.chat.full_name}!\n"
        f"Io sono Garvis, un bot ideato e programmato da Cristian (@matem817)\n"
        f"I comandi che supporto sono:\n"
        f"/help : mostra questo messaggio\n\n"
        f"/buongiorno : mostra le materie che avrai in orario oggi\n\n"
        f"/orariodomani: mostra le materie che avrai in orario domani\n\n"
        f"Se a questi due comandi aggiungi una classe allora vedrai il suo orario\n"
        f"Es. /buongiorno 4C mostrerà l'orario per oggi della 4c\n\n"
        f"/orarioper : mostra l'orario che avrai in un gioano che specifichi tu\n"
        f"/ic : imposta la classe a cui fai parte in modo che ti possa dare l'orario corretto\n"
        f"Attualmente la versione del mio codice è {VERSION}"
    )



@baseRouter.message(Command("buongiorno"))
async def get_today_classes(message: aio_types.Message) -> None:
    class_to_show = None
    if not await has_class(message): return
    command_args = (message.text or "").strip().lower().split()
    today = datetime.datetime.today().weekday()
    if len(command_args) == 1:
        class_to_show=get_user_class(message.chat.id)
        await message.answer(
            f"Buongiorno {get_username(message.chat)}!\n"
            f"L'orario di oggi è:\n"
            f"{get_for_day(class_to_show or "", today)}"
        )

    if len(command_args) > 1:
        if is_class_supported(command_args[1].upper()):
            class_to_show = command_args[1].upper()
        else:
            await message.answer(
                f"Non conosco l'orario della classe inserita. x-x\n"
            )
            return
        await message.answer(
            f"Buongiorno {get_username(message.chat)}!\n"
            f"L'orario di oggi per la {class_to_show} è:\n"
            f"{get_for_day(class_to_show, today)}"
        )
    schange = mng_variazioni.get_var_for_class(datetime.date.today(), class_to_show or "")
    if not schange:
        return
    await message.answer(
        variazioni_orario.pretty_print(schange)
    )

@baseRouter.message(Command("orariodomani"))
async def get_tomorrow_classes(message: aio_types.Message) -> None:
    class_to_show=None
    if not await has_class(message): return
    command_args = (message.text or "").strip().lower().split()
    tomorrow = (datetime.datetime.today().weekday() + 1) % 7
    if len(command_args) == 1:
        class_to_show=get_user_class(message.chat.id)
        await message.answer(
            f"Ciao {get_username(message.chat)}!\n"
            f"L'orario di domani sarà:\n"
            f"{get_for_day(class_to_show or "", tomorrow)}"
        )
    if len(command_args) > 1:
        if is_class_supported(command_args[1].upper()):
            class_to_show = command_args[1].upper()
        else:
            await message.answer(
                f"Non conosco l'orario della classe inserita. x-x\n"
            )
            return
        await message.answer(
            f"Ciao {get_username(message.chat)}!\n"
            f"L'orario di domani per la {class_to_show} sarà:\n"
            f"{get_for_day(class_to_show, tomorrow)}"
        )
    schange = mng_variazioni.get_var_for_class(datetime.date.today() + timedelta(days=1), class_to_show or "")
    if not schange:
        return
    await message.answer(
        variazioni_orario.pretty_print(schange)
    )

@baseRouter.message()
async def message_handler(message: aio_types.Message):
    await message.answer(
        "Scusa ma non capisco il tuo messaggio. :c\n"
        "Fai /help per una lista dei comandi disponibili. :D",
        reply_markup=ReplyKeyboardRemove(),
    )

async def main() -> None:
    bot = aiogram.Bot(botToken, session=session)
    await dispatcher.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
