
from services.http_client import get_json


BASE_URL = "https://store.steampowered.com/api"


async def obter_detalhes(
    session,
    app_id,
    filtros="price_overview",
):
    app_id = str(app_id)

    if not app_id.isdigit() or int(app_id) <= 0:
        return None

    params = {
        "appids": app_id,
        "cc": "br",
        "l": "brazilian",
    }

    if filtros:
        params["filters"] = filtros

    dados = await get_json(
        session,
        f"{BASE_URL}/appdetails",
        params=params,
        expected_type=dict,
    )

    if not dados:
        return None

    resultado = dados.get(app_id)

    if not isinstance(resultado, dict):
        return None

    if not resultado.get("success"):
        return None

    detalhes = resultado.get("data")

    if not isinstance(detalhes, dict):
        return None

    return detalhes


async def obter_preco(session, app_id):
    detalhes = await obter_detalhes(session, app_id)

    if not detalhes:
        return None

    preco = detalhes.get("price_overview")

    if not isinstance(preco, dict):
        return None

    return preco


async def obter_vitrine(session):
    dados = await get_json(
        session,
        f"{BASE_URL}/featuredcategories/",
        params={
            "cc": "br",
            "l": "brazilian",
        },
        expected_type=dict,
    )

    if not dados:
        return None

    ofertas = dados.get("specials")

    if not isinstance(ofertas, dict):
        return None

    itens = ofertas.get("items")

    if not isinstance(itens, list):
        return None

    return itens


async def pesquisar_jogo_steam(session, nome):
    dados = await get_json(
        session,
        f"{BASE_URL}/storesearch/",
        params={
            "term": nome,
            "cc": "br",
            "l": "brazilian",
        },
        expected_type=dict,
    )

    if dados is None:
        return None

    itens = dados.get("items")

    if not isinstance(itens, list):
        return None

    return [
        item for item in itens
        if isinstance(item, dict)
    ]


async def obter_informacoes_jogo(session, app_id):
    return await obter_detalhes(
        session,
        app_id,
        filtros=None,
    )
