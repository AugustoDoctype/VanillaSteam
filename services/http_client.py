
import asyncio
import aiohttp

from utils.logger import logger
from urllib.parse import urlparse

from services.cache import (
    cache_steam,
    cache_cheapshark,
    cache_currency,
)


HEADERS = {
    "User-Agent": "VanillaSteam/1.0",
    "Accept": "application/json",
}

TIMEOUT = aiohttp.ClientTimeout(total=15)
MAX_RETRIES = 3


def criar_sessao():
    return aiohttp.ClientSession(
        headers=HEADERS,
        timeout=TIMEOUT,
    )
def selecionar_cache(url):
    host = urlparse(url).hostname

    caches = {
        "store.steampowered.com": cache_steam,
        "www.cheapshark.com": cache_cheapshark,
        "economia.awesomeapi.com.br": cache_currency,
    }

    return caches.get(host)


def gerar_chave_cache(url, params=None):
    parametros = tuple(
        sorted((str(k), str(v)) for k, v in (params or {}).items())
    )

    return url, parametros


async def get_json(
    session,
    url,
    params=None,
    expected_type=None,
    use_cache=True,
):
    cache = selecionar_cache(url) if use_cache else None
    chave = gerar_chave_cache(url, params)

    # Verifica se existe uma resposta armazenada
    if cache is not None:
        dados = cache.get(chave)

        if dados is not None:
            if expected_type is None or isinstance(dados, expected_type):
                logger.info(f"CACHE HIT: {url}")
                return dados

            cache.delete(chave)

    # Consulta a API quando não há cache válido
    for tentativa in range(MAX_RETRIES):
        espera = 2 ** tentativa

        try:
            async with session.get(url, params=params) as response:
                if response.status == 200:
                    dados = await response.json()

                    if expected_type and not isinstance(
                        dados, expected_type
                    ):
                        logger.warning(
                            f"Formato inesperado: {url}"
                        )
                        return None

                    if cache is not None:
                        cache.set(chave, dados)

                    logger.info(f"API OK: {url}")
                    return dados

                if response.status == 429:
                    retry_after = response.headers.get("Retry-After")

                    try:
                        espera = max(1, float(retry_after))
                    except (ValueError, TypeError):
                        pass

                    logger.warning(
                        f"Rate limit em {url}. Espera: {espera}s"
                    )

                    if espera > 60:
                        return None

                elif 500 <= response.status < 600:
                    logger.warning(
                        f"API indisponível: HTTP {response.status}"
                    )

                else:
                    logger.error(
                        f"Erro HTTP {response.status} em {url}"
                    )
                    return None

        except (aiohttp.ContentTypeError, ValueError) as erro:
            logger.error(f"Resposta JSON inválida: {erro}")
            return None

        except (aiohttp.ClientError, asyncio.TimeoutError) as erro:
            logger.warning(
                f"Tentativa {tentativa + 1}/{MAX_RETRIES}: {erro}"
            )

        if tentativa < MAX_RETRIES - 1:
            await asyncio.sleep(espera)

    logger.error(f"Limite de tentativas atingido: {url}")
    return None
