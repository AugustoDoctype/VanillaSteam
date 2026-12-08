
import discord

from math import isfinite
from datetime import datetime, timezone
from discord import app_commands
from discord.ext import commands

from config import COR_PRINCIPAL
from core.ofertas import formatar_preco

from services.http_client import criar_sessao

from services.cheapshark import (
    buscar_jogo,
    obter_historico,
    obter_lojas,
)

from services.steam import (
    pesquisar_jogo_steam,
    obter_informacoes_jogo,
)

from services.currency import obter_cotacao_dolar
from utils.logger import logger


class Busca(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(
        name="buscar",
        description="Consulte preços e histórico de um jogo.",
    )
    @app_commands.describe(
        nome="Nome do jogo que deseja pesquisar"
    )
    @app_commands.checks.cooldown(1, 15)
    async def buscar(
        self,
        interaction: discord.Interaction,
        nome: app_commands.Range[str, 1, 100],
    ):
        await interaction.response.defer(thinking=True)

        nome = nome.strip()

        if not nome:
            await interaction.edit_original_response(
                content="Informe um nome válido."
            )
            return

        logger.info(f"/buscar: {nome}")

        try:
            async with criar_sessao() as session:

                # Pesquisa prioritária na Steam
                resultados = await pesquisar_jogo_steam(
                    session, nome
                )

                if not resultados:
                    mensagem = (
                        "Serviço de pesquisa indisponível."
                        if resultados is None
                        else "Nenhum jogo encontrado."
                    )

                    await interaction.edit_original_response(
                        content=mensagem
                    )
                    return

                # Prioriza correspondência exata
                jogo = next(
                    (
                        item for item in resultados
                        if str(item.get("name", "")).casefold()
                        == nome.casefold()
                    ),
                    resultados[0],
                )

                app_id = str(jogo.get("id") or "")

                if not app_id.isdigit() or int(app_id) <= 0:
                    await interaction.edit_original_response(
                        content="AppID inválido."
                    )
                    return

                detalhes = await obter_informacoes_jogo(
                    session, app_id
                )

                if not detalhes:
                    await interaction.edit_original_response(
                        content="Detalhes do jogo indisponíveis."
                    )
                    return

                titulo = detalhes.get("name") or nome
                gratuito = detalhes.get("is_free") is True
                preco = detalhes.get("price_overview")

                historico = None
                cotacao = None
                lojas = []

                # Consulta comercial apenas para jogos pagos
                if not gratuito:
                    resultados_cs = await buscar_jogo(
                        session, titulo, limite=10
                    )

                    # Confirma que o histórico pertence
                    # ao mesmo jogo da Steam
                    for item in resultados_cs or []:
                        if not isinstance(item, dict):
                            continue

                        if str(item.get("steamAppID")) != app_id:
                            continue

                        game_id = item.get("gameID")

                        if game_id:
                            historico = await obter_historico(
                                session, game_id
                            )
                        break

                    if historico:
                        cotacao = await obter_cotacao_dolar(
                            session
                        )

                        lojas = (
                            await obter_lojas(session) or []
                        )

            # Construção do embed
            embed = discord.Embed(
                title=titulo[:256],
                url=(
                    f"https://store.steampowered.com/app/{app_id}"
                ),
                color=COR_PRINCIPAL,
            )

            imagem = detalhes.get("header_image")

            if imagem:
                embed.set_image(url=imagem)

            # Preço e disponibilidade
            if gratuito:
                embed.description = (
                    "🟢 **Jogo gratuito (Free-to-Play)**"
                )

                embed.add_field(
                    name="Preço",
                    value="Gratuito",
                    inline=False,
                )

            elif (
                isinstance(preco, dict)
                and preco.get("currency") == "BRL"
            ):
                atual = (
                    preco.get("final_formatted")
                    or formatar_preco(preco["final"])
                )

                original = (
                    preco.get("initial_formatted")
                    or formatar_preco(preco["initial"])
                )

                desconto = int(
                    preco.get("discount_percent", 0)
                )

                if desconto > 0:
                    embed.description = "🔥 **Promoção ativa!**"

                    embed.add_field(
                        name="Preço original",
                        value=f"~~{original}~~",
                        inline=True,
                    )

                    embed.add_field(
                        name="Preço atual",
                        value=f"**{atual}**",
                        inline=True,
                    )

                    embed.add_field(
                        name="Desconto",
                        value=f"{desconto}%",
                        inline=True,
                    )

                else:
                    embed.add_field(
                        name="Preço atual",
                        value=atual,
                        inline=False,
                    )

            else:
                embed.add_field(
                    name="Preço",
                    value="Preço regional indisponível.",
                    inline=False,
                )

            # Histórico internacional
            if historico:
                minima = historico.get(
                    "cheapestPriceEver", {}
                )

                try:
                    valor_usd = float(minima["price"])

                    if not isfinite(valor_usd) or valor_usd < 0:
                        raise ValueError("Preço inválido")

                    texto = f"US$ {valor_usd:.2f}"

                    if cotacao is not None:
                        estimativa = valor_usd * cotacao

                        texto += (
                            f"\nConversão estimada: "
                            f"R$ {estimativa:.2f}"
                        )

                    if minima.get("date"):
                        data = datetime.fromtimestamp(
                            minima["date"],
                            tz=timezone.utc,
                        ).strftime("%d/%m/%Y")

                        texto += f"\nRegistrado em: {data}"

                    texto += (
                        "\n*Histórico internacional, não "
                        "representa a mínima brasileira.*"
                    )

                    embed.add_field(
                        name="📉 Menor preço registrado",
                        value=texto,
                        inline=False,
                    )

                except (
                    KeyError,
                    TypeError,
                    ValueError,
                    OverflowError,
                    OSError,
                ):
                    logger.warning(
                        f"Histórico inválido: {titulo}"
                    )

                # Lojas alternativas
                mapa_lojas = {
                    str(loja["storeID"]): loja["storeName"]
                    for loja in lojas
                    if isinstance(loja, dict)
                    and "storeID" in loja
                    and "storeName" in loja
                    and str(loja.get("isActive")) == "1"
                }

                alternativas = []

                for oferta in historico.get("deals", []) or []:
                    if not isinstance(oferta, dict):
                        continue

                    loja_id = str(oferta.get("storeID"))

                    if loja_id == "1":
                        continue

                    nome_loja = mapa_lojas.get(loja_id)
                    deal_id = oferta.get("dealID")

                    if not nome_loja or not deal_id:
                        continue

                    try:
                        valor = float(oferta["price"])

                        if not isfinite(valor) or valor < 0:
                            continue

                        alternativas.append(
                            (valor, nome_loja, deal_id)
                        )

                    except (KeyError, TypeError, ValueError):
                        continue

                alternativas.sort(key=lambda item: item[0])

                linhas = []

                for valor, loja, deal_id in alternativas[:5]:
                    linha = f"**{loja}** — US$ {valor:.2f}"

                    if cotacao is not None:
                        linha += (
                            f" (~R$ {valor * cotacao:.2f})"
                        )

                    linha += (
                        "\n[Acessar oferta]"
                        "(https://www.cheapshark.com/"
                        f"redirect?dealID={deal_id})"
                    )

                    if len("\n".join(linhas + [linha])) > 1000:
                        break

                    linhas.append(linha)

                if linhas:
                    embed.add_field(
                        name="🌍 Lojas alternativas",
                        value="\n".join(linhas),
                        inline=False,
                    )

            embed.add_field(
                name="Loja oficial",
                value=(
                    "[Abrir na Steam]"
                    f"(https://store.steampowered.com/app/{app_id})"
                ),
                inline=False,
            )

            embed.set_footer(
                text="Vanilla Engine • Steam e CheapShark"
            )

            await interaction.edit_original_response(
                embed=embed
            )

        except Exception:
            logger.exception("Erro no comando /buscar")

            await interaction.edit_original_response(
                content="Não foi possível concluir a pesquisa.",
                embed=None,
            )

    async def cog_app_command_error(self, interaction, error):
        if isinstance(error, app_commands.CommandOnCooldown):
            mensagem = (
                f"Aguarde {error.retry_after:.0f}s "
                "antes de pesquisar novamente."
            )
        else:
            logger.error(
                f"Erro em /buscar: {error}",
                exc_info=error,
            )
            mensagem = "Erro ao executar a pesquisa."

        if interaction.response.is_done():
            await interaction.followup.send(
                mensagem,
                ephemeral=True,
            )
        else:
            await interaction.response.send_message(
                mensagem,
                ephemeral=True,
            )


async def setup(bot):
    await bot.add_cog(Busca(bot))
