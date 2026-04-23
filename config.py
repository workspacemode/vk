import os
from dotenv import load_dotenv

load_dotenv()

VK_GROUP_TOKEN = os.getenv('VK_GROUP_TOKEN', '').strip()
VK_GROUP_ID_RAW = os.getenv('VK_GROUP_ID', '').strip()

if not VK_GROUP_TOKEN:
    raise ValueError('Не найден VK_GROUP_TOKEN в .env')

if not VK_GROUP_ID_RAW.isdigit():
    raise ValueError('VK_GROUP_ID должен быть числом')

VK_GROUP_ID = int(VK_GROUP_ID_RAW)

ANTI_FLOOD_SECONDS = 1.5
MAX_MESSAGE_LEN = 300
DATABASE_PATH = 'bot.db'
