
import discord

from config import (
    COR_PRINCIPAL,
    COR_SUCESSO,
    COR_HYPE,
    EMOJIS_RANK,
)


def criar_embed_ofertas(jogos, categoria="premium"):
    configuracoes = {
        "premium": (
            "🏆 Melhores Ofertas Premium",
            COR_PRINCIPAL,
        ),
        "hype": (
            "🔥 Radar de Jogos Populares",
            COR_HYPE,
        ),
        "indies": (
            "💎 Joias Escondidas",
            COR_SUCESSO,
        ),
        "vitrine": (
            "🎮 Vitrine de Ofertas Steam",
            COR_PRINCIPAL,
        ),
    }

    titulo, cor = configuracoes.get(
        categoria, configuracoes["premium"]
    )

    embed = discord.Embed(
        title=titulo,
        color=cor,
    )

    if not jogos:
        embed.description = (
            "Nenhuma oferta encontrada no momento."
        )
        return embed

    linhas = []

    for i, jogo in enumerate(jogos[:20]):
        rank = (
            EMOJIS_RANK[i]
            if i < len(EMOJIS_RANK)
            else f"#{i + 1}"
        )

        nome = discord.utils.escape_markdown(
            jogo["titulo"][:100]
        )

        desconto = jogo["desconto_fmt"]
        atual = jogo["preco_atual"]
        original = jogo["preco_original"]
        link = jogo["link"]

        linha = (
            f"{rank} **[{nome}]({link})**\n"
            f"└ `{desconto} OFF` | "
            f"~~{original}~~ → **{atual}**"
        )

        if jogo.get("nota"):
            linha += f" | ⭐ {jogo['nota']}"

        candidato = "\n\n".join(linhas + [linha])

        if len(candidato) > 4000:
            break

        linhas.append(linha)

    embed.description = "\n\n".join(linhas)

    embed.set_footer(
        text=(
            f"Vanilla Engine • {len(linhas)} ofertas "
            "• Preços regionais BRL"
        )
    )

    return embed


def criar_embed_detalhes(jogo):
    embed = discord.Embed(
        title=jogo["titulo"][:256],
        url=jogo["link"],
        color=COR_PRINCIPAL,
    )

    if jogo.get("desconto_raw", 0) >= 90:
        embed.description = (
            "🔥 **DESCONTO EXCEPCIONAL!**"
        )

    embed.add_field(
        name="Preço atual",
        value=jogo["preco_atual"],
        inline=True,
    )

    embed.add_field(
        name="Preço original",
        value=jogo["preco_original"],
        inline=True,
    )

    embed.add_field(
        name="Desconto",
        value=jogo["desconto_fmt"],
        inline=True,
    )

    if "nota" in jogo:
        embed.add_field(
            name="Aprovação",
            value=jogo["nota"],
            inline=True,
        )

    if "popularidade" in jogo:
        embed.add_field(
            name="Avaliações",
            value=f"{jogo['popularidade']:,}",
            inline=True,
        )

    app_id = jogo.get("id")

    if app_id:
        embed.set_image(
            url=(
                "https://cdn.akamai.steamstatic.com/"
                f"steam/apps/{app_id}/header.jpg"
            )
        )

    embed.set_footer(
        text="Vanilla Engine • Steam Brasil"
    )

    return embed
