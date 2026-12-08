
import discord

from discord import app_commands
from discord.ext import commands

from services.http_client import criar_sessao

from core.ofertas import (
    buscar_promocoes_premium,
    buscar_promocoes_hype,
    buscar_promocoes_indies,
)

from core.vitrine import obter_aba_ofertas

from views.embeds import criar_embed_ofertas
from views.ofertas import PainelOfertasView

from utils.logger import logger


class Ofertas(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    async def enviar_ofertas(
        self,
        interaction,
        categoria,
        funcao_busca,
    ):
        await interaction.response.defer(thinking=True)

        logger.info(
            f"/{categoria} solicitado por "
            f"{interaction.user}"
        )

        try:
            async with criar_sessao() as session:
                jogos = await funcao_busca(session)

            if not jogos:
                await interaction.edit_original_response(
                    content=(
                        "Nenhuma oferta disponível "
                        "ou serviço temporariamente indisponível."
                    )
                )
                return

            embed = criar_embed_ofertas(
                jogos,
                categoria,
            )

            view = PainelOfertasView(
                jogos=jogos,
                autor_id=interaction.user.id,
                categoria=categoria,
            )

            mensagem = await interaction.edit_original_response(
                embed=embed,
                view=view,
            )

            view.message = mensagem

        except Exception:
            logger.exception(
                f"Falha ao consultar categoria {categoria}"
            )

            await interaction.edit_original_response(
                content="Não foi possível consultar as ofertas.",
                embed=None,
                view=None,
            )

    @app_commands.command(
        name="ofertas",
        description="Exibe as melhores ofertas premium da Steam.",
    )
    @app_commands.checks.cooldown(1, 30)
    async def ofertas(self, interaction: discord.Interaction):
        await self.enviar_ofertas(
            interaction,
            "premium",
            buscar_promocoes_premium,
        )

    @app_commands.command(
        name="hype",
        description="Encontre ofertas de jogos populares.",
    )
    @app_commands.checks.cooldown(1, 30)
    async def hype(self, interaction: discord.Interaction):
        await self.enviar_ofertas(
            interaction,
            "hype",
            buscar_promocoes_hype,
        )

    @app_commands.command(
        name="indies",
        description="Descubra jogos bem avaliados em promoção.",
    )
    @app_commands.checks.cooldown(1, 30)
    async def indies(self, interaction: discord.Interaction):
        await self.enviar_ofertas(
            interaction,
            "indies",
            buscar_promocoes_indies,
        )

    @app_commands.command(
        name="vitrine",
        description="Consulte os destaques da loja Steam.",
    )
    @app_commands.checks.cooldown(1, 15)
    async def vitrine(self, interaction: discord.Interaction):
        await self.enviar_ofertas(
            interaction,
            "vitrine",
            obter_aba_ofertas,
        )

    async def cog_app_command_error(self, interaction, error):
        if isinstance(error, app_commands.CommandOnCooldown):
            mensagem = (
                "Aguarde "
                f"{error.retry_after:.0f} segundos "
                "antes de utilizar este comando novamente."
            )
        else:
            logger.error(
                f"Erro em Slash Command: {error}",
                exc_info=error,
            )
            mensagem = "Ocorreu um erro ao executar o comando."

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
    await bot.add_cog(Ofertas(bot))
