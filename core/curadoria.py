from math import log10
import re

from core.ofertas import numero


def preco_centavos(jogo):
    preco = str(jogo.get("preco_atual", "")).strip()
    partes = re.fullmatch(r"R\$\s*([0-9]+(?:\.[0-9]{3})*),([0-9]{2})", preco)
    if partes:
        reais, centavos = partes.groups()
        return int(reais.replace(".", "")) * 100 + int(centavos)
    if preco.casefold() in {"grátis", "gratuito", "free"}:
        return 0
    return None


def percentual(valor):
    valor = numero(str(valor).strip().strip("-%"))
    return min(100, max(0, valor))


def desconto_oferta(jogo):
    return percentual(jogo.get("desconto_raw", jogo.get("desconto_fmt")))


def pontuar(jogo):
    # Escala logarítmica para que grandes volumes de avaliações
    # não dominem desconto, aprovação e preço.
    votos = max(0, numero(jogo.get("popularidade")))
    popularidade = min(1, log10(1 + votos) / 6)
    aprovacao = percentual(jogo.get("nota")) or 70
    preco = preco_centavos(jogo)
    acessibilidade = 0 if preco is None else 1 / (1 + preco / 5000)
    return (
        30 * desconto_oferta(jogo) / 100
        + 25 * popularidade
        + 25 * aprovacao / 100
        + 20 * acessibilidade
    )


def curar_edicao(categorias, historico):
    penalidades = {}
    for posicao, app_id in enumerate(historico):
        penalidades.setdefault(app_id, 60 - 8 * posicao)

    def pontuacao_destaque(jogo):
        return pontuar(jogo) - penalidades.get(str(jogo["id"]), 0)

    candidatos = [
        (categoria, jogo)
        for categoria, jogos in categorias.items()
        for jogo in jogos
    ]
    categoria_destaque, destaque = max(
        candidatos, key=lambda candidato: pontuacao_destaque(candidato[1])
    )
    melhores = [
        (categoria, max(restantes, key=pontuar))
        for categoria, jogos in categorias.items()
        if (restantes := [jogo for jogo in jogos if jogo["id"] != destaque["id"]])
    ]
    melhores.sort(key=lambda item: (item[0] != categoria_destaque, pontuar(item[1])),
                  reverse=True)
    return destaque, melhores[:3]
