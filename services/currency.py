
from math import isfinite

from services.http_client import get_json
from utils.logger import logger


BASE_URL = "https://economia.awesomeapi.com.br/json/last/USD-BRL"


async def obter_cotacao_dolar(session):
    dados = await get_json(
        session,
        BASE_URL,
        expected_type=dict,
    )

    if not dados:
        logger.warning("Cotação do dólar indisponível.")
        return None

    try:
        cotacao = float(dados["USDBRL"]["bid"])

        if not isfinite(cotacao) or cotacao <= 0:
            raise ValueError("Cotação inválida")

        return cotacao

    except (KeyError, TypeError, ValueError) as erro:
        logger.error(f"Erro ao interpretar cotação: {erro}")
        return None
