from aiogram.fsm.state import State, StatesGroup


class Estimate(StatesGroup):
    type = State()
    problem = State()
    photos = State()
    comment = State()
    contact = State()


class StatusLookup(StatesGroup):
    number = State()


class MasterPrice(StatesGroup):
    amount = State()


class NewOrder(StatesGroup):
    title = State()
    price = State()
    ready = State()
