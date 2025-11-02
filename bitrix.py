import os
import requests
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

load_dotenv()

BITRIX_WEBHOOK = os.getenv("BITRIX_WEBHOOK")


def get_new_leads():
    """Получаем лиды со статусом NEW, созданные больше 2 часов назад."""
    two_hours_ago = (datetime.now(timezone.utc) - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%S%z")

    params = {
        "filter": {
            "STATUS_ID": "NEW",
            "<DATE_CREATE": two_hours_ago
        },
        "select": ["ID", "TITLE", "PHONE", "DATE_CREATE"]
    }

    response = requests.get(f"{BITRIX_WEBHOOK}/crm.lead.list.json", params=params)
    data = response.json()

    if not response.ok:
        print("❌ Ошибка Bitrix:", data)
        return []

    return data.get("result", [])


def add_comment_to_lead(lead_id: int, text: str):
    """Добавляем комментарий к лиду."""
    params = {
        "fields": {
            "ENTITY_ID": lead_id,
            "ENTITY_TYPE": "lead",
            "COMMENT": text
        }
    }
    r = requests.post(f"{BITRIX_WEBHOOK}/crm.lead.comment.add.json", json=params)
    print(f"💬 Добавлен комментарий к лиду {lead_id}: {r.text}")


def create_task_for_lead(lead_id: int, text: str = "Follow up lead"):
    """Создаём задачу в Bitrix с дедлайном через 2 часа."""
    deadline = (datetime.now(timezone.utc) + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%S%z")

    params = {
        "fields": {
            "TITLE": f"Связаться с лидом #{lead_id}",
            "DESCRIPTION": text,
            "DEADLINE": deadline
        }
    }
    r = requests.post(f"{BITRIX_WEBHOOK}/tasks.task.add.json", json=params)
    print(f"🕒 Создана задача для лида {lead_id}: {r.text}")
