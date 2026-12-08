
import os
from datetime import time, timezone, timedelta
from pathlib import Path
from dotenv import load_dotenv

RAIZ_PROJETO = Path(__file__).resolve().parent
load_dotenv(RAIZ_PROJETO / ".env")

# Credenciais e configurações do Discord
TOKEN = (os.getenv("DISCORD_TOKEN") or "").strip()


def ler_inteiro(nome, padrao):
    valor = (os.getenv(nome) or "").strip() or padrao
    if not valor.isascii() or not valor.isdecimal() or len(valor) > 20:
        raise ValueError(f"{nome} deve ser um número inteiro positivo.")
    return int(valor)


ID_CANAL_OFERTAS = ler_inteiro("ID_CANAL_OFERTAS", "0")
COMMAND_PREFIX = "!"

# Identidade visual — Vanilla Engine

MARCA = "VANILLA"
RODAPE = "Vanilla Engine • Steam Brasil"

COR_PRINCIPAL = 0x1B2838
COR_SECUNDARIA = 0x2A475E
COR_DESTAQUE = 0x66C0F4
COR_SUCESSO = 0xA4D007
COR_PREMIUM = 0xE6B450
COR_HYPE = 0xF59E42
COR_INDIES = 0x2ECC71
COR_ERRO = 0xED4245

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

JORNAL_DB_PATH = Path(os.getenv("JORNAL_DB_PATH") or "data/vanilla_daily.sqlite3")
if not JORNAL_DB_PATH.is_absolute():
    JORNAL_DB_PATH = RAIZ_PROJETO / JORNAL_DB_PATH

JORNAL_RETENCAO_DIAS = ler_inteiro("JORNAL_RETENCAO_DIAS", "30")
if JORNAL_RETENCAO_DIAS < 1:
    raise ValueError("JORNAL_RETENCAO_DIAS deve ser maior que zero.")
