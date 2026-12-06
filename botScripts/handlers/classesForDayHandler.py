from aiogram import Router, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove

from botScripts.classDataHandler import get_user_class, is_class_supported
from botScripts.orario import get_for_day, get_day_from_string
router = Router()

class States(StatesGroup):
    weekDay = State()
    choseClass = State()

async def has_class(message: types.Message) -> bool:
    if get_user_class(message.chat.id) is None:
        await message.answer(
            f"Per poter eseguire questo comando devo prima conoscere la tua classe. :D\n"
            f"Fai /ic per impostarla. ^-^\n"
        )
        return False
    return True

@router.message(Command("orarioper"))
async def get_classes_for_day(message: types.Message, state: FSMContext) -> None:
    if not await has_class(message): return
    command_args = (message.text or "").strip().lower().split()
    if len(command_args)==1:
        await message.answer(
            f"Dimmi per quale giorno della settimana vuoi vedere l'orario?",
            reply_markup = ReplyKeyboardMarkup(
                keyboard=[
                    [
                        KeyboardButton(text="Lun"),
                        KeyboardButton(text="Mar"),
                        KeyboardButton(text="Mer"),
                        KeyboardButton(text="Gio"),
                        KeyboardButton(text="Ven"),
                        KeyboardButton(text="Sab"),
                    ]
                ],
                resize_keyboard=True,
            )
        )
        await state.set_state(States.weekDay)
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
        f"{get_for_day(class_to_show or "", day_num)}"
    )

@router.message(States.weekDay)
async def got_week_day(message: types.Message, state: FSMContext) -> None:
    response=message.text.lower().strip()
    day_num, full_day_name = get_day_from_string(response)
    if day_num == -1:
        await message.answer(
            f"Il giorno inserito non sembra valido, riprova.\n"
            f"Digita /cancel per annullare"
        )
        return
    await message.answer(
        "Per quale classe vuoi vedere l'orario?",
        reply_markup = ReplyKeyboardMarkup(
            keyboard=[[
                KeyboardButton(text=get_user_class(message.chat.id) or "1A")
            ]],
            resize_keyboard=True,
        )
    )
    await state.set_state(States.choseClass)
    await state.update_data(day=(day_num, full_day_name))

@router.message(States.choseClass)
async def got_chosen_class(message: types.Message, state: FSMContext) -> None:
    response=message.text.upper().strip()
    if not is_class_supported(response):
        await message.answer("La classe inserita non è supportata, riprova.\n"
                             "Digita /cancel per annullare.")
        return
    data = await state.get_data()
    day_num, full_day_name = data["day"]
    await message.answer(
        f"L'orario della {response} per {full_day_name} è:\n"
        f"{get_for_day(response or "", day_num)}",
        reply_markup=ReplyKeyboardRemove(),
    )
    await state.clear()

