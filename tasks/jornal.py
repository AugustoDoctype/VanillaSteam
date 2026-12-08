import asyncio
import sqlite3
from datetime import datetime
from uuid import uuid4

import discord
from discord.ext import commands, tasks

from config import (
    ID_CANAL_OFERTAS,
    HORARIOS_JORNAL,
    JORNAL_DB_PATH,
    JORNAL_RETENCAO_DIAS,
    fuso_brasilia,
)

from services.http_client import criar_sessao

from core.curadoria import curar_edicao
from core.ofertas import (
    buscar_promocoes_premium,
    buscar_promocoes_hype,
    buscar_promocoes_indies,
)

from core.vitrine import obter_aba_ofertas
from services.edicoes import RepositorioEdicoes
from views.editorial import EditorialView
from views.jornal import BotaoCategoria, JornalView, TODAS
from utils.logger import logger


class Jornal(commands.Cog):

    def __init__(self, bot):
        self.bot = bot
        self.lock = asyncio.Lock()
        self.edicoes = RepositorioEdicoes(JORNAL_DB_PATH, JORNAL_RETENCAO_DIAS)

    async def cog_load(self):
        try:
            await asyncio.to_thread(self.edicoes.inicializar)
        except (OSError, sqlite3.Error):
            logger.exception("Não foi possível inicializar o banco do Vanilla Daily.")
        self.bot.add_dynamic_items(BotaoCategoria)
        self.jornal_automatico.start()

    def cog_unload(self):
        self.jornal_automatico.cancel()
        self.bot.remove_dynamic_items(BotaoCategoria)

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

            selecoes = {}
            publicados = set()

            for categoria, jogos in categorias:
                exclusivos = []

                for jogo in jogos:
                    app_id = str(jogo["id"])

                    if app_id in publicados:
                        continue

                    publicados.add(app_id)
                    exclusivos.append(jogo)

                selecoes[categoria] = exclusivos

            if not publicados:
                logger.warning("Jornal sem ofertas válidas.")
                return "Nenhuma oferta válida encontrada."

            agora = datetime.now(fuso_brasilia)
            data = agora.strftime("%d/%m/%Y")

            edicao = (
                "Edição Matinal"
                if agora.hour < 12
                else "Edição da Tarde"
            )

            edicao_id = uuid4().hex
            historico = await asyncio.to_thread(self.edicoes.destaques_recentes)
            destaque, previas = curar_edicao(selecoes, historico)
            view = JornalView(edicao_id, edicao, data, selecoes, destaque, previas)
            # Grave a seleção antes do envio para que os botões possam responder
            # mesmo se o Discord aceitar a mensagem e a conexão cair em seguida.
            await asyncio.to_thread(self.edicoes.salvar, edicao_id, selecoes)
            await canal.send(view=view, files=view.criar_anexos())

            try:
                await asyncio.to_thread(
                    self.edicoes.registrar_destaque, edicao_id, destaque["id"]
                )
            except (OSError, sqlite3.Error):
                logger.exception("Não foi possível registrar o destaque publicado.")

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

    async def abrir_categoria(self, interaction, edicao_id, categoria):
        await interaction.response.defer(thinking=True, ephemeral=True)

        try:
            titulo = None
            estilo = categoria
            if categoria == TODAS:
                edicao = await asyncio.to_thread(self.edicoes.obter_edicao, edicao_id)
                jogos = [jogo for selecao in (edicao or {}).values() for jogo in selecao]
                titulo = "Todas as ofertas"
                estilo = "premium"
            else:
                jogos = await asyncio.to_thread(
                    self.edicoes.obter_categoria, edicao_id, categoria
                )
            if not jogos:
                await interaction.edit_original_response(
                    content="Esta seleção do Vanilla Daily não está mais disponível."
                )
                return

            view = EditorialView(jogos, interaction.user.id, estilo, titulo=titulo)
            view.message = await interaction.edit_original_response(
                view=view, attachments=view.criar_anexos()
            )
        except Exception:
            logger.exception("Falha ao abrir categoria do Vanilla Daily.")
            await interaction.edit_original_response(
                content="Não foi possível abrir a seleção."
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
