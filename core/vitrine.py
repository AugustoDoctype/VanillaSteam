
from services.steam import obter_vitrine
from core.ofertas import formatar_preco
from utils.logger import logger


async def obter_aba_ofertas(session, limite=5):
    itens = await obter_vitrine(session)

    if not itens:
        return []

    jogos = []
    ids = set()
    titulos = set()

    for item in itens:
        if len(jogos) >= limite:
            break

        if not isinstance(item, dict):
            continue

        try:
            app_id = str(item.get("id") or "")
            titulo = str(item.get("name") or "").strip()

            if not app_id.isdigit() or int(app_id) <= 0:
                continue

            if not titulo:
                continue

            if app_id in ids or titulo.casefold() in titulos:
                continue

            desconto = int(item.get("discount_percent") or 0)
            preco_original = item.get("original_price")
            preco_atual = item.get("final_price")

            if not 0 < desconto <= 100:
                continue

            if preco_atual is None or preco_original is None:
                continue

            if not 0 <= preco_atual < preco_original:
                continue

            jogos.append({
                "id": app_id,
                "titulo": titulo,
                "preco_atual": formatar_preco(preco_atual),
                "preco_original": formatar_preco(preco_original),
                "desconto_raw": desconto,
                "desconto_fmt": f"{desconto}%",
                "link": (
                    f"https://store.steampowered.com/app/{app_id}"
                ),
            })

            ids.add(app_id)
            titulos.add(titulo.casefold())

        except (TypeError, ValueError, KeyError, OverflowError) as erro:
            logger.warning(f"Item inválido na vitrine: {erro}")

    return jogos
