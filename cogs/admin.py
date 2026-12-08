
import discord

from discord import app_commands
from discord.ext import commands

from utils.logger import logger


class Admin(commands.Cog):

    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(
        name="forcarjornal",
        description="Publica manualmente o Vanilla Daily.",
    )
    @app_commands.guild_only()
    async def forcarjornal(
        self,
        interaction: discord.Interaction,
    ):
        if not await self.bot.is_owner(interaction.user):
            await interaction.response.send_message(
                "Você não possui autorização.",
                ephemeral=True,
            )
            return

        await interaction.response.defer(
            thinking=True,
            ephemeral=True,
        )

        jornal = self.bot.get_cog("Jornal")

        if jornal is None:
            await interaction.edit_original_response(
                content="Módulo do jornal indisponível."
            )
            return

        logger.info(
            f"Publicação manual solicitada por "
            f"{interaction.user}"
        )

        resultado = await jornal.publicar()

        await interaction.edit_original_response(
            content=resultado
        )


async def setup(bot):
    await bot.add_cog(Admin(bot))
