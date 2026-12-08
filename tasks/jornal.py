
import asyncio
import discord

from datetime import datetime
from discord.ext import commands, tasks

from config import (
    ID_CANAL_OFERTAS,
    HORARIOS_JORNAL,
    fuso_brasilia,
)

from services.http_client import criar_sessao

from core.ofertas import (
    buscar_promocoes_premium,
    buscar_promocoes_hype,
    buscar_promocoes_indies,
)

from core.vitrine import obter_aba_ofertas
from views.embeds import criar_embed_ofertas
from utils.logger import logger


class Jornal(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        self.lock = asyncio.Lock()

    async def cog_load(self):
        self.jornal_automatico.start()

    def cog_unload(self):
        self.jornal_automatico.cancel()

    async def publicar(self):

        if self.lock.locked():
            return "Já existe uma edição em processamento."

        async with self.lock:
            return await self.gerar_edicao()

    async def gerar_edicao(self):
        logger.info("Iniciando Vanilla Daily.")

        try:
            canal = self.bot.get_channel(ID_CANAL_OFERTAS)

            if canal is None:
                canal = await self.bot.fetch_channel(
                    ID_CANAL_OFERTAS
                )

            async with criar_sessao() as session:
                premium = await buscar_promocoes_premium(session)
                hype = await buscar_promocoes_hype(session)
                indies = await buscar_promocoes_indies(session)
                vitrine = await obter_aba_ofertas(session)

            categorias = [
                ("premium", premium[:10]),
                ("vitrine", vitrine[:5]),
                ("hype", hype[:3]),
                ("indies", indies[:3]),
            ]

            embeds = []
            publicados = set()

            for categoria, jogos in categorias:
                exclusivos = []

                for jogo in jogos:
                    app_id = jogo["id"]

                    if app_id in publicados:
                        continue

                    publicados.add(app_id)
                    exclusivos.append(jogo)

                if exclusivos:
                    embeds.append(
                        criar_embed_ofertas(
                            exclusivos, categoria
                        )
                    )

            if not embeds:
                logger.warning("Jornal sem ofertas válidas.")
                return "Nenhuma oferta válida encontrada."

            agora = datetime.now(fuso_brasilia)
            data = agora.strftime("%d/%m/%Y")

            edicao = (
                "Edição Matinal"
                if agora.hour < 12
                else "Edição da Tarde"
            )

            cabecalho = discord.Embed(
                title="📰 VANILLA DAILY",
                description=(
                    f"**{edicao} • {data}**\n\n"
                    "Confira os destaques e as melhores "
                    "ofertas selecionadas na Steam Brasil."
                ),
                color=0x1B2838,
            )

            await canal.send(embed=cabecalho)

            for embed in embeds:
                await canal.send(embed=embed)

            logger.info(
                f"Vanilla Daily publicado: "
                f"{len(publicados)} jogos únicos."
            )

            return (
                "Jornal publicado com sucesso! "
                f"{len(publicados)} jogos únicos."
            )

        except discord.Forbidden:
            logger.exception("Sem permissão no canal.")
            return "Sem permissão para publicar no canal."

        except discord.NotFound:
            logger.exception("Canal não encontrado.")
            return "Canal de ofertas não encontrado."

        except Exception:
            logger.exception("Falha no Vanilla Daily.")
            return (
                "Falha na publicação. "
                "Consulte os logs."
            )

    @tasks.loop(time=HORARIOS_JORNAL)
    async def jornal_automatico(self):
        resultado = await self.publicar()
        logger.info(resultado)

    @jornal_automatico.before_loop
    async def aguardar_bot(self):
        await self.bot.wait_until_ready()


async def setup(bot):
    await bot.add_cog(Jornal(bot))
