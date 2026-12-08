
from services.http_client import get_json


BASE_URL = "https://www.cheapshark.com/api/1.0"


async def buscar_ofertas(
    session,
    pagina=0,
    quantidade=60,
    ordenacao="DealRating",
):
    params = {
        "storeID": 1,
        "sortBy": ordenacao,
        "onSale": 1,
        "pageSize": max(1, min(quantidade, 60)),
        "pageNumber": pagina,
    }

    return await get_json(
        session,
        f"{BASE_URL}/deals",
        params=params,
        expected_type=list,
    )


async def buscar_jogo(session, nome, limite=1):
    params = {
        "title": nome,
        "limit": limite,
    }

    return await get_json(
        session,
        f"{BASE_URL}/games",
        params=params,
        expected_type=list,
    )


async def obter_historico(session, game_id):
    return await get_json(
        session,
        f"{BASE_URL}/games",
        params={"id": game_id},
        expected_type=dict,
    )


async def obter_lojas(session):
    return await get_json(
        session,
        f"{BASE_URL}/stores",
        expected_type=list,
    )
