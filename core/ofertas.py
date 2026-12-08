
import asyncio

from services.cheapshark import buscar_ofertas
from services.steam import obter_preco
from utils.logger import logger


def formatar_preco(valor):
    return f"R$ {valor / 100:.2f}".replace(".", ",")


def numero(valor, padrao=0):
    try:
        return float(valor)
    except (TypeError, ValueError, OverflowError):
        return padrao


async def validar_jogo(session, jogo):
    app_id = str(jogo.get("steamAppID") or "")

    if not app_id.isdigit() or int(app_id) <= 0:
        return None

    info = await obter_preco(session, app_id)

    if not info or info.get("currency") != "BRL":
        return None

    try:
        desconto = int(info["discount_percent"])

        if not 50 <= desconto <= 100:
            return None

        preco_atual = (
            info.get("final_formatted")
            or formatar_preco(info["final"])
        )

        preco_original = (
            info.get("initial_formatted")
            or formatar_preco(info["initial"])
        )

        popularidade = int(
            numero(jogo.get("steamRatingCount"))
        )

        nota = int(
            numero(jogo.get("steamRatingPercent"))
        )

        return {
            "id": app_id,
            "titulo": jogo.get("title") or "Jogo desconhecido",
            "preco_atual": preco_atual,
            "preco_original": preco_original,
            "desconto_raw": desconto,
            "desconto_fmt": f"{desconto}%",
            "popularidade": popularidade,
            "nota": f"{nota}%",
            "link": (
                f"https://store.steampowered.com/app/{app_id}"
            ),
        }

    except (KeyError, TypeError, ValueError, OverflowError) as erro:
        logger.warning(
            f"Dados inválidos para AppID {app_id}: {erro}"
        )
        return None


def classificar_candidato(jogo, categoria):
    preco = numero(jogo.get("normalPrice"))
    votos = numero(jogo.get("steamRatingCount"))
    nota = numero(jogo.get("steamRatingPercent"))
    desconto = numero(jogo.get("savings"))

    if desconto < 50:
        return False

    if categoria == "premium":
        return (
            preco >= 14.99
            and votos >= 5000
            and nota >= 80
        )

    if categoria == "hype":
        return votos >= 40000

    if categoria == "indies":
        return (
            0 < preco <= 20
            and nota >= 92
            and 1000 <= votos <= 25000
        )

    return False


async def buscar_candidatos(session, categoria):
    candidatos = []
    adicionados = set()

    ordenacao = (
        "Reviews" if categoria == "hype" else "DealRating"
    )

    for pagina in range(5):
        dados = await buscar_ofertas(
            session,
            pagina=pagina,
            quantidade=60,
            ordenacao=ordenacao,
        )

        if not dados:
            break

        for jogo in dados:
            if not isinstance(jogo, dict):
                continue

            app_id = str(jogo.get("steamAppID") or "")

            if not app_id.isdigit() or int(app_id) <= 0:
                continue

            if app_id in adicionados:
                continue

            if classificar_candidato(jogo, categoria):
                candidatos.append(jogo)
                adicionados.add(app_id)

        if len(candidatos) >= 40:
            break

    candidatos.sort(
        key=lambda jogo: numero(jogo.get("savings")),
        reverse=True,
    )

    return candidatos


async def processar_candidatos(session, candidatos, limite):
    jogos = []

    for candidato in candidatos:
        if len(jogos) >= limite:
            break

        resultado = await validar_jogo(session, candidato)

        if resultado:
            jogos.append(resultado)

        await asyncio.sleep(0.8)

    jogos.sort(
        key=lambda jogo: jogo["desconto_raw"],
        reverse=True,
    )

    return jogos


async def buscar_promocoes_premium(session):
    candidatos = await buscar_candidatos(session, "premium")

    return await processar_candidatos(
        session, candidatos, 20
    )


async def buscar_promocoes_hype(session):
    candidatos = await buscar_candidatos(session, "hype")

    return await processar_candidatos(
        session, candidatos, 5
    )


async def buscar_promocoes_indies(session):
    candidatos = await buscar_candidatos(session, "indies")

    return await processar_candidatos(
        session, candidatos, 5
    )
