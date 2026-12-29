from aiogram.fsm.state import State, StatesGroup


class AddProduct(StatesGroup):
    waiting_url = State()
    waiting_condition = State()
    waiting_target_price = State()


class EditTracking(StatesGroup):
    waiting_condition = State()
    waiting_target_price = State()


class ContactUs(StatesGroup):
    waiting_message = State()
    waiting_rating = State()


class Broadcast(StatesGroup):
    waiting_message = State()
    confirming = State()
