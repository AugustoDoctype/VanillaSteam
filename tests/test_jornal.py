import asyncio
import json
import sqlite3
import unittest

from contextlib import asynccontextmanager, closing
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import discord
from discord.components import _component_factory
from discord.ext import commands
from PIL import Image

from core.curadoria import curar_edicao, pontuar, preco_centavos
from tasks import jornal
from views.editorial import EditorialView
from views.jornal import BotaoCategoria, NOME_ETIQUETA, NOME_INDICADORES


def jogo(app_id):
    return {
        "id": app_id,
        "titulo": f"Jogo {app_id}",
        "preco_original": "R$ 50,00",
        "preco_atual": "R$ 10,00",
        "desconto_fmt": "80%",
        "link": f"https://store.steampowered.com/app/{app_id}",
    }


@asynccontextmanager
async def sessao_falsa():
    yield object()


class TesteJornal(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        pasta = self.enterContext(TemporaryDirectory())
        self.caminho = Path(pasta) / "data" / "daily.sqlite3"
        self.enterContext(patch.object(jornal, "JORNAL_DB_PATH", self.caminho))
        self.enterContext(patch.object(jornal, "criar_sessao", sessao_falsa))
        self.enterContext(patch.object(jornal, "logger"))
        self.enterContext(patch.object(type(jornal.Jornal.jornal_automatico), "start"))
        self.canal = SimpleNamespace(send=AsyncMock())
        self.bot = await self.novo_bot()

    async def novo_bot(self):
        bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
        self.addAsyncCleanup(bot.close)
        await bot.__aenter__()
        await jornal.setup(bot)
        return bot

    async def publicar(self, premium=(), vitrine=(), hype=(), indies=()):
        with (
            patch.object(self.bot, "get_channel", return_value=self.canal),
            patch.object(jornal, "buscar_promocoes_premium", return_value=premium),
            patch.object(jornal, "obter_aba_ofertas", return_value=vitrine),
            patch.object(jornal, "buscar_promocoes_hype", return_value=hype),
            patch.object(jornal, "buscar_promocoes_indies", return_value=indies),
        ):
            return await self.bot.get_cog("Jornal").publicar()

    async def clicar(self, bot, componentes, custom_id):
        store = bot._connection._view_store
        mensagem_publica = SimpleNamespace(
            id=123,
            interaction_metadata=None,
            flags=SimpleNamespace(components_v2=True),
            edit=AsyncMock(),
            components=[
                _component_factory(c, bot._connection) for c in componentes
            ],
        )
        interaction = SimpleNamespace(
            client=bot,
            message=mensagem_publica,
            user=SimpleNamespace(id=42),
            data={"custom_id": custom_id, "component_type": 2},
            response=SimpleNamespace(defer=AsyncMock(), edit_message=AsyncMock()),
            edit_original_response=AsyncMock(),
        )
        store.dispatch_view(2, custom_id, interaction)
        await self.aguardar_resposta(interaction)
        mensagem_publica.edit.assert_not_called()
        interaction.response.edit_message.assert_not_called()
        interaction.response.defer.assert_awaited_once_with(thinking=True, ephemeral=True)
        return interaction.edit_original_response.await_args.kwargs

    async def aguardar_resposta(self, interaction):
        async with asyncio.timeout(3):
            while not interaction.edit_original_response.await_count:
                await asyncio.sleep(0.01)

    async def test_mensagem_unica_e_categoria_paginada_apos_reinicio(self):
        premium = [jogo(i) for i in range(1, 7)]
        resultado = await self.publicar(premium, [jogo("1"), jogo(7)], [jogo(7)])
        self.assertIn("7 jogos únicos", resultado)
        self.canal.send.assert_awaited_once()
        dados = self.canal.send.await_args.kwargs
        self.assertEqual(set(dados), {"view", "files"})
        self.assertEqual(
            [arquivo.filename for arquivo in dados["files"]],
            [NOME_ETIQUETA, NOME_INDICADORES],
        )
        for arquivo in dados["files"]:
            self.addCleanup(arquivo.close)
            with Image.open(BytesIO(arquivo.fp.read())) as imagem:
                self.assertEqual(imagem.format, "PNG")
                imagem.verify()

        view = dados["view"]
        self.assertTrue(view.is_persistent())
        botoes = [i for i in view.walk_children() if isinstance(i, BotaoCategoria)]
        self.assertEqual([b.categoria for b in botoes], ["todas", "premium", "vitrine"])
        self.assertEqual(botoes[0].item.style, discord.ButtonStyle.success)
        self.assertEqual(botoes[0].item.label, "Explorar todas as ofertas (7)")
        self.assertEqual(botoes[1].item.label, "Premium · 6")
        self.assertEqual(botoes[2].item.label, "Vitrine · 1")
        componentes = view.to_components()
        self.assertIn("attachment://" + NOME_ETIQUETA, str(componentes))
        self.assertIn("attachment://" + NOME_INDICADORES, str(componentes))
        self.assertIn("7 jogos únicos · Maior desconto 80% · Menor preço R$ 10,00", str(componentes))
        self.assertLessEqual(view.total_children_count, 40)

        await self.bot.close()
        outro_bot = await self.novo_bot()
        painel = await self.clicar(outro_bot, componentes, botoes[0].custom_id)
        editorial = painel["view"]
        self.assertIn("Todas as ofertas", str(editorial.to_components()))
        self.assertEqual(editorial.jogos, premium + [jogo(7)])
        painel_categoria = await self.clicar(outro_bot, componentes, botoes[1].custom_id)
        self.assertEqual(painel_categoria["view"].jogos, premium)
        for anexo in painel_categoria["attachments"]:
            self.addCleanup(anexo.close)
        self.assertIsInstance(editorial, EditorialView)
        self.assertEqual(editorial.autor_id, 42)
        for anexo in painel["attachments"]:
            self.addCleanup(anexo.close)

        paginacao = SimpleNamespace(
            message=SimpleNamespace(attachments=painel["attachments"]),
            response=SimpleNamespace(edit_message=AsyncMock()),
        )
        await editorial.proxima_pagina(paginacao)
        self.assertEqual(editorial.pagina, 1)
        anexos = paginacao.response.edit_message.await_args.kwargs["attachments"]
        self.assertEqual([anexo.filename for anexo in anexos], ["vanilla_preco_pagina_2.png"])
        for anexo in anexos:
            self.addCleanup(anexo.close)

        with closing(sqlite3.connect(self.caminho)) as banco, banco:
            banco.execute("UPDATE edicoes SET criada_em = 0")
        expirado = await self.clicar(outro_bot, componentes, botoes[0].custom_id)
        self.assertIn("não está mais disponível", expirado["content"])
        outro_bot.get_cog("Jornal").edicoes.inicializar()
        with closing(sqlite3.connect(self.caminho)) as banco:
            self.assertEqual(banco.execute("SELECT COUNT(*) FROM edicoes").fetchone(), (0,))

    async def test_sem_ofertas_e_com_lock(self):
        self.assertIn("Nenhuma oferta", await self.publicar())
        async with self.bot.get_cog("Jornal").lock:
            self.assertIn("em processamento", await self.publicar([jogo(1)]))
        self.canal.send.assert_not_called()

    async def test_falha_no_banco_impede_envio(self):
        edicoes = self.bot.get_cog("Jornal").edicoes
        with patch.object(edicoes, "salvar", side_effect=sqlite3.OperationalError):
            self.assertIn("Falha na publicação", await self.publicar([jogo(1)]))
        self.canal.send.assert_not_called()

    async def test_envio_indeterminado_preserva_edicao_e_libera_lock(self):
        self.canal.send.side_effect = TimeoutError
        self.assertIn("Falha na publicação", await self.publicar([jogo(1)]))
        self.canal.send.assert_awaited_once()
        self.assertFalse(self.bot.get_cog("Jornal").lock.locked())
        botoes = self.canal.send.await_args.kwargs["view"].walk_children()
        botao = next(i for i in botoes if isinstance(i, BotaoCategoria))
        repositorio = self.bot.get_cog("Jornal").edicoes
        self.assertEqual(repositorio.obter_categoria(botao.edicao_id, "premium"), [jogo(1)])
        self.assertEqual(repositorio.destaques_recentes(), [])

    async def test_etiqueta_indisponivel_exibe_preco_em_texto(self):
        with (
            patch("views.editorial.criar_tag_preco", side_effect=RuntimeError),
            patch("views.editorial.logger"),
            patch("views.jornal.criar_faixa_indicadores", side_effect=RuntimeError),
            patch("views.jornal.logger"),
        ):
            self.assertIn("publicado com sucesso", await self.publicar(vitrine=[jogo(1)]))
        dados = self.canal.send.await_args.kwargs
        self.assertEqual(dados["files"], [])
        componentes = str(dados["view"].to_components())
        self.assertIn("1 jogo único · Maior desconto 80% · Menor preço R$ 10,00", componentes)
        self.assertNotIn("attachment://", componentes)

    async def test_rotacao_apos_reinicio(self):
        jogos = [jogo(1), jogo(2)]
        self.assertIn("publicado com sucesso", await self.publicar(premium=jogos))
        await self.bot.close()
        self.bot = await self.novo_bot()
        self.assertIn("publicado com sucesso", await self.publicar(premium=jogos))
        repositorio = self.bot.get_cog("Jornal").edicoes
        self.assertEqual(repositorio.destaques_recentes(), ["2", "1"])
        for chamada in self.canal.send.await_args_list:
            for arquivo in chamada.kwargs["files"]:
                self.addCleanup(arquivo.close)

    async def test_botao_v2_e_banco_sem_historico(self):
        edicao_id = "a" * 32
        with closing(sqlite3.connect(self.caminho)) as banco, banco:
            banco.execute("DROP TABLE destaques")
            banco.execute(
                "INSERT INTO edicoes VALUES (?, unixepoch(), ?)",
                (edicao_id, json.dumps({"premium": [jogo(1)]})),
            )

        bot = await self.novo_bot()
        view_v2 = discord.ui.LayoutView(timeout=None)
        botao = BotaoCategoria(edicao_id, "premium")
        view_v2.add_item(discord.ui.Container(discord.ui.ActionRow(botao)))
        painel = await self.clicar(bot, view_v2.to_components(), botao.custom_id)
        self.assertEqual(painel["view"].jogos, [jogo(1)])
        self.assertEqual(bot.get_cog("Jornal").edicoes.destaques_recentes(), [])
        for arquivo in painel["attachments"]:
            self.addCleanup(arquivo.close)

    def test_curadoria_e_precos(self):
        comum = jogo(1)
        favorito = dict(jogo(2), popularidade=100000, nota="96%", preco_atual="R$ 2,06")
        vitrine = dict(jogo(3), preco_atual="R$ 1.234,56")
        categorias = {"premium": [comum, favorito], "vitrine": [vitrine],
                      "hype": [jogo(4)], "indies": [jogo(5)]}
        self.assertEqual(preco_centavos(vitrine), 123456)
        self.assertEqual(preco_centavos(dict(vitrine, preco_atual="Grátis")), 0)
        self.assertGreater(pontuar(favorito), pontuar(comum))
        destaque, previas = curar_edicao(categorias, [])
        self.assertEqual(destaque, favorito)
        self.assertEqual(len(previas), 3)
        self.assertEqual({categoria for categoria, _ in previas}, {"vitrine", "hype", "indies"})
        self.assertNotIn(destaque, [jogo for _, jogo in previas])
