
import os
from datetime import time, timezone, timedelta
from dotenv import load_dotenv

load_dotenv()

# Credenciais e configurações do Discord
TOKEN = os.getenv("DISCORD_TOKEN")
ID_CANAL_OFERTAS = int(os.getenv("ID_CANAL_OFERTAS", "0"))
COMMAND_PREFIX = "!"

# Identidade visual
COR_PRINCIPAL = 0x1B2838
COR_SUCESSO = 0x2ECC71
COR_HYPE = 0xE91E63

EMOJIS_RANK = [
    "🥇", "🥈", "🥉", "4️⃣", "5️⃣",
    "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"
]

LOJAS_CHEAPSHARK = {
    "1": "Steam",
    "3": "Green Man Gaming",
    "7": "GOG",
    "25": "Epic Games",
}

# Agendamentos
fuso_brasilia = timezone(timedelta(hours=-3))

HORARIOS_JORNAL = [
    time(hour=10, minute=0, tzinfo=fuso_brasilia),
    time(hour=14, minute=30, tzinfo=fuso_brasilia),
]
