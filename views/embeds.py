
import discord

from datetime import datetime, timezone

from config import (
    COR_DESTAQUE,
    COR_SUCESSO,
    COR_PREMIUM,
    COR_HYPE,
    COR_INDIES,
)


CATEGORIAS = {
    "premium": {
        "titulo": "The Premium Drop.",
        "subtitulo": "PREMIUM COLLECTION",
        "descricao": (
            "Uma curadoria de títulos bem avaliados "
            "com descontos expressivos."
        ),
        "cor": COR_PREMIUM,
    },
    "hype": {
        "titulo": "The Popular Drop.",
        "subtitulo": "COMMUNITY FAVORITES",
        "descricao": (
            "Os favoritos da comunidade "
            "Steam em promoção."
        ),
        "cor": COR_HYPE,
    },
    "indies": {
        "titulo": "Hidden Gems.",
        "subtitulo": "DISCOVERY COLLECTION",
        "descricao": (
            "Experiências memoráveis. "
            "Preços surpreendentes."
        ),
        "cor": COR_INDIES,
    },
    "vitrine": {
        "titulo": "Steam Spotlight.",
        "subtitulo": "STORE SELECTION",
        "descricao": (
            "Uma seleção dos destaques "
            "da loja Steam Brasil."
        ),
        "cor": COR_DESTAQUE,
    },
}


def obter_capa(app_id):
    if not app_id:
        return None

    return (
        "https://cdn.akamai.steamstatic.com/"
        f"steam/apps/{app_id}/header.jpg"
    )


def formatar_desconto(jogo):
    desconto = str(
        jogo.get("desconto_fmt", "0%")
    )

    return f"-{desconto.lstrip('-')}"


def criar_embed_base(titulo, subtitulo, cor):
    embed = discord.Embed(
        title=titulo,
        color=cor,
        timestamp=datetime.now(timezone.utc),
    )

    embed.set_author(
        name=f"V A N I L L A  /  {subtitulo}"
    )

    embed.set_footer(
        text="Vanilla Editorial • Steam Brasil"
    )

    return embed


def formatar_linha(jogo, posicao=None):
    nome = discord.utils.escape_markdown(
        jogo["titulo"][:100]
    )

    desconto = formatar_desconto(jogo)
    atual = jogo["preco_atual"]
    original = jogo["preco_original"]
    link = jogo["link"]

    prefixo = (
        f"`{posicao + 1:02d}` · "
        if posicao is not None
        else ""
    )

    return (
        f"{prefixo}**[{nome}]({link})**\n"
        f"`{desconto}` · **{atual}** · "
        f"~~{original}~~"
    )


def criar_embed_ofertas(jogos, categoria="premium"):
    estilo = CATEGORIAS.get(
        categoria,
        CATEGORIAS["premium"],
    )

    embed = criar_embed_base(
        titulo=estilo["titulo"],
        subtitulo=estilo["subtitulo"],
        cor=estilo["cor"],
    )

    if not jogos:
        embed.description = (
            "Nenhuma oportunidade encontrada "
            "nesta seleção."
        )
        return embed

    destaque = jogos[0]

    nome = discord.utils.escape_markdown(
        destaque["titulo"][:100]
    )

    desconto = formatar_desconto(destaque)

    embed.description = (
        f"*{estilo['descricao']}*\n\n"
        f"### 01 / Destaque da seleção\n"
        f"**[{nome}]({destaque['link']})**\n"
        f"`{desconto}` · "
        f"**{destaque['preco_atual']}** · "
        f"~~{destaque['preco_original']}~~"
    )

    if destaque.get("nota"):
        embed.description += (
            f"\n-# {destaque['nota']} "
            "de aprovação na Steam"
        )

    capa = obter_capa(destaque.get("id"))

    if capa:
        embed.set_image(url=capa)

    # Demais ofertas, divididas dinamicamente
    # para respeitar os limites do Discord.

    blocos = []
    bloco_atual = []

    for i, jogo in enumerate(jogos[1:20], start=1):
        linha = formatar_linha(jogo, i)

        candidato = "\n\n".join(
            bloco_atual + [linha]
        )

        if len(candidato) > 1000:
            if bloco_atual:
                blocos.append(
                    "\n\n".join(bloco_atual)
                )

            bloco_atual = []

        bloco_atual.append(linha)

    if bloco_atual:
        blocos.append(
            "\n\n".join(bloco_atual)
        )

    exibidos = 1

    for i, bloco in enumerate(blocos):
        titulo_bloco = (
            "02 / Outras oportunidades"
            if i == 0
            else "Continuação da seleção"
        )

        if len(embed) + len(bloco) + len(titulo_bloco) > 5800:
            break

        embed.add_field(
            name=titulo_bloco,
            value=bloco,
            inline=False,
        )

        exibidos += bloco.count("\n\n") + 1

    embed.set_footer(
        text=(
            f"Vanilla Editorial • "
            f"{exibidos} ofertas • Steam Brasil"
        )
    )

    return embed


def criar_embed_detalhes(jogo):
    desconto = jogo.get("desconto_raw", 0)

    cor = (
        COR_SUCESSO
        if desconto >= 70
        else COR_DESTAQUE
    )

    embed = criar_embed_base(
        titulo=jogo["titulo"][:256],
        subtitulo="THE GAME PROFILE",
        cor=cor,
    )

    embed.url = jogo["link"]

    chamada = (
        "Desconto excepcional."
        if desconto >= 90
        else "Uma oportunidade em destaque."
    )

    embed.description = (
        f"*{chamada}*\n\n"
        "### 01 / A oferta\n"
        f"## {jogo['preco_atual']}\n"
        f"`{formatar_desconto(jogo)}` · "
        f"Antes: ~~{jogo['preco_original']}~~"
    )

    if jogo.get("nota"):
        embed.add_field(
            name="02 / Aprovação",
            value=f"**{jogo['nota']}**",
            inline=True,
        )

    if jogo.get("popularidade") is not None:
        quantidade = (
            f"{jogo['popularidade']:,}"
            .replace(",", ".")
        )

        embed.add_field(
            name="Avaliações",
            value=quantidade,
            inline=True,
        )

    embed.add_field(
        name="Disponibilidade",
        value=f"[Acessar Steam]({jogo['link']})",
        inline=False,
    )

    capa = obter_capa(jogo.get("id"))

    if capa:
        embed.set_image(url=capa)

    return embed
