
import discord

from discord.ext import commands

from config import TOKEN, ID_CANAL_OFERTAS
from utils.logger import logger


EXTENSOES = [
    "cogs.ofertas",
    "cogs.busca",
    "tasks.jornal",
    "cogs.admin",
]


class VanillaBot(commands.Bot):

    async def setup_hook(self):

        for extensao in EXTENSOES:
            await self.load_extension(extensao)
            logger.info(f"Módulo carregado: {extensao}")

        sincronizados = await self.tree.sync()

        logger.info(
            f"{len(sincronizados)} "
            "Slash Commands sincronizados."
        )

        for comando in sincronizados:
            logger.info(
                f"Comando registrado: /{comando.name}"
            )

    async def on_ready(self):
        logger.info(
            f"Vanilla Engine online como {self.user}"
        )


intents = discord.Intents.default()

bot = VanillaBot(
    command_prefix=commands.when_mentioned,
    intents=intents,
    allowed_mentions=discord.AllowedMentions.none(),
    help_command=None,
)


if __name__ == "__main__":

    if not TOKEN or TOKEN == "seu_token_aqui":
        raise RuntimeError(
            "DISCORD_TOKEN não configurado."
        )

    if ID_CANAL_OFERTAS <= 0:
        raise RuntimeError(
            "ID_CANAL_OFERTAS não configurado."
        )

    bot.run(TOKEN)
