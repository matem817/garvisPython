from aiogram import Router, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from botScripts.classDataHandler import is_class_supported, set_user_class

router = Router(name="SetClassRouter")

class IcStates(StatesGroup):
    sayClass=State()

@router.message(Command("ic"))
async def set_class(message: types.Message, state: FSMContext) -> None:
    command_args = (message.text or "").strip().lower().split()
    if len(command_args)==2:
        if is_class_supported(command_args[1]):
            set_user_class(message.chat.id, command_args[1])
            await message.answer(
                f"Ok! La tua classe è stata impostata su {command_args[1]}\n"
            )
            return
        await message.answer(
            f" Non conosco l'orario della classe \"{command_args[1]}\" :/\n"
        )
        return
    else:
        await state.set_state(IcStates.sayClass)
        await message.answer("Ok dimmi a che classe fai parte :D")

@router.message(IcStates.sayClass)
async def set_class(message: types.Message, state: FSMContext) -> None:
    _class=message.text.strip().lower()
    if not is_class_supported(_class):
        await message.answer(
            f" Non conosco l'orario della classe \"{_class}\" :/\n"
            f"Inserisci un altra classe oppure scrivi \"/cancel\"."
        )
        return
    await state.clear()
    set_user_class(message.chat.id, _class)
    await message.answer(f"Ok, la classe è stata impostata su {_class}")

