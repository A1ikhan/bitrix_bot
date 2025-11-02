import asyncio
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from dotenv import load_dotenv
from bitrix import get_new_leads, add_comment_to_lead, create_task_for_lead

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
MANAGER_CHAT_ID = int(os.getenv("MANAGER_CHAT_ID"))

bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher()


async def send_leads():
    """Отправка списка лидов менеджеру."""
    leads = get_new_leads()
    if not leads:
        await bot.send_message(MANAGER_CHAT_ID, "✅ Новых 'залежавшихся' лидов нет.")
        return

    for lead in leads:
        title = lead.get("TITLE", "Без названия")
        phone = lead.get("PHONE", [{}])[0].get("VALUE", "Нет телефона")
        lead_id = lead["ID"]

        text = f"📋 *{title}*\n📞 {phone}\n🆔 ID: {lead_id}"

        # Inline-кнопки
        kb = InlineKeyboardBuilder()
        kb.button(text="✅ Позвонил", callback_data=f"called_{lead_id}")
        kb.button(text="💬 Написал", callback_data=f"wrote_{lead_id}")
        kb.button(text="⏳ Отложить", callback_data=f"delay_{lead_id}")
        kb.adjust(1)

        await bot.send_message(
            MANAGER_CHAT_ID,
            text,
            reply_markup=kb.as_markup(),
            parse_mode="Markdown"
        )


@dp.message(Command("check"))
async def manual_check(message: types.Message):
    """Ручная проверка по команде /check"""
    await send_leads()


@dp.callback_query(F.data.startswith("called_"))
async def handle_called(callback: types.CallbackQuery):
    lead_id = callback.data.split("_")[1]
    add_comment_to_lead(lead_id, "Менеджер позвонил.")
    await callback.message.edit_text(f"📞 Лид {lead_id}: отмечен как *Позвонил* ✅", parse_mode="Markdown")
    await callback.answer("Комментарий добавлен!")


@dp.callback_query(F.data.startswith("wrote_"))
async def handle_wrote(callback: types.CallbackQuery):
    lead_id = callback.data.split("_")[1]
    add_comment_to_lead(lead_id, "Менеджер написал сообщение.")
    await callback.message.edit_text(f"💬 Лид {lead_id}: отмечен как *Написал* ✅", parse_mode="Markdown")
    await callback.answer("Комментарий добавлен!")


@dp.callback_query(F.data.startswith("delay_"))
async def handle_delay(callback: types.CallbackQuery):
    lead_id = callback.data.split("_")[1]
    create_task_for_lead(lead_id, "Отложить обработку на 2 часа.")
    await callback.message.edit_text(f"⏳ Лид {lead_id}: *отложен на 2 часа* ✅", parse_mode="Markdown")
    await callback.answer("Задача создана!")


async def scheduler():
    """Каждые 2 часа проверяет Bitrix и шлёт напоминания"""
    while True:
        await send_leads()
        await asyncio.sleep(2 * 60 * 60)  # 2 часа


async def main():
    print("🚀 Бот запущен (aiogram 3.x)")
    asyncio.create_task(scheduler())
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
