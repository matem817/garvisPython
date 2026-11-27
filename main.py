import logging
import sys
import aiogram
import asyncio
import datetime
import aiogram.types as aio_types
from aiogram.filters import Command
from aiogram.client.session.aiohttp import AiohttpSession
import launcher.settingParser as sP
from filepaths import LOGSFOLDER
from botScripts.classDataHandler import ClassDataHandler, is_class_supported, get_user_class
from botScripts.orario import get_for_day, get_day_from_string

VERSION = "0.6.0beta"

botToken=sP.ReadSettings().token
if botToken is None:
    botToken=input("Enter bot token: ")
    sP.write_setting("token", botToken)
else:
    print("Bot Token is set in settings, to change it modify launcher\\settings.json: \"token\": \"<YOUR TOKEN>\"")

dH= ClassDataHandler()

session = AiohttpSession()
dispatcher = aiogram.Dispatcher()

@dispatcher.message(Command("start"))
async def start_message(message: aio_types.Message) -> None:
    await message.answer(
        f"Ciao {message.chat.full_name}!\n"
        f"Io sono Garvis, un bot ideato e programmato da Cristian (@matem817)\n"
        f"Nasco dall'esigenza di avere uno strumento che mi dicesse l'orario "
        f"di scuola senza stare a cercare nelle grandi tabelle che la scuola"
        f"ci mostra\n"
        f"Per conoscere tutte le mie funzioni esegui /help\n"
    )

@dispatcher.message(Command("help"))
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
        f"i giorni vanno abbreviati alle loro prime 3 lettere.\n"
        f"Es. /orarioper lun\n"
        f"Se invece specifichi anche la classe (es. /orarioper lun 3c) verrà mostrato l'orario per quella classe.\n\n"
        f"/ic : imposta la classe a cui fai parte in modo che ti possa dare l'orario corretto\n"
        f"Andrebbe usato così: /ic <la tua classe>\n\n"
        f"Se vuoi ricevere notifiche sui nuovi aggiornamenti del mio codice entra in questo canale:\n"
        f"https://t.me/+bab75uskl0xiMWZk\n"
        f"Attualmente la versione del mio codice è {VERSION}"
    )

@dispatcher.message(Command("ic"))
async def set_class(message: aio_types.Message) -> None:
    command_args = (message.text or "").strip().lower().split()
    if len(command_args)==2:
        if is_class_supported(command_args[1]):
            dH.set_user_class(message.chat.id, command_args[1])
            await message.answer(
                f"Ok! La tua classe è stata impostata su {command_args[1]}\n"
            )
            return
        await message.answer(
            f" Non conosco l'orario della classe \"{command_args[1]}\" :/\n"
        )
        return
    await message.answer(
        "Sembra che tu non abbia inserito il comando correttamente. .-.\n"
        "Andrebbe scritto così: /ic 4C\n"
    )

def has_class(message: aio_types.Message) -> bool:
    if get_user_class(message.chat.id) is None:
        message.answer(
            f"Per poter eseguire questo comando devo prima conoscere la tua classe. :D\n"
            f"Fai /ic <la tua classe> per impostarla. ^-^\n"
        )
        return False
    return True

def get_username(message_chat: aio_types.Message.chat) -> str:
    return message_chat.first_name

@dispatcher.message(Command("buongiorno"))
async def get_today_classes(message: aio_types.Message) -> None:
    if not has_class(message): return
    command_args = (message.text or "").strip().lower().split()
    today = datetime.datetime.today().weekday()
    if len(command_args) == 1:
        await message.answer(
            f"Buongiorno {get_username(message.chat)}!\n"
            f"L'orario di oggi è:\n"
            f"{get_for_day(get_user_class(message.chat.id) or "", today)}"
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

@dispatcher.message(Command("orariodomani"))
async def get_tomorrow_classes(message: aio_types.Message) -> None:
    if not has_class(message): return
    command_args = (message.text or "").strip().lower().split()
    tomorrow = (datetime.datetime.today().weekday() + 1) % 7
    if len(command_args) == 1:
        await message.answer(
            f"Ciao {get_username(message.chat)}!\n"
            f"L'orario di domani sarà:\n"
            f"{get_for_day(get_user_class(message.chat.id) or "", tomorrow)}"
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

@dispatcher.message(Command("orarioper"))
async def get_classes_for_day(message: aio_types.Message) -> None:
    if not has_class(message): return
    command_args = (message.text or "").strip().lower().split()
    if len(command_args)==1:
        await message.answer(
                    f"La sintassi del comando sembra essere sbagliata. x-x\n"
                    f"Andrebbe usato così: /orarioper <lun, mar, mer...>\n"
                    f"es.: /orarioper lun\n")
        return
    day_num, full_day_name = get_day_from_string(command_args[1])
    if day_num == -1:
        await message.answer(
            f"Il giorno inserito non sembra essere valido. u.u\n"
            f"I giorni della settimana vanno abbreviati alle prime 3 lettere. :3\n"
        )
        return
    class_to_show = get_user_class(message.chat.id)
    if len(command_args)>2:
        if is_class_supported(command_args[2].upper()):
            class_to_show=command_args[2].upper()
        else:
            await message.answer(
                f"Non conosco l'orario della classe inserita. x-x\n"
            )
            return

    await message.answer(
        f"L'orario della {class_to_show} per {full_day_name} è:\n"
        f"{get_for_day(class_to_show, day_num)}"
    )




@dispatcher.message()
async def message_handler(message: aio_types.Message):
    await message.answer(
        "Scusa ma non capisco il tuo messaggio. :c\n"
        "Fai /help per una lista dei comandi disponibili. :D"
    )

async def main() -> None:
    bot = aiogram.Bot(botToken, session=session)
    await dispatcher.start_polling(bot)

if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG,
                        format='%(asctime)s | %(filename)s | %(levelname)s: %(message)s',
                        handlers = [
                            logging.StreamHandler(sys.stdout),  # Log su stdout
                            logging.FileHandler(f"{LOGSFOLDER}/garvisLog{datetime.datetime.today().date()}.log", mode="a", encoding="utf-8")
                        ]
                    )
    asyncio.run(main())
