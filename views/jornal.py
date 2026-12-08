from io import BytesIO

import discord

from config import COR_PRINCIPAL
from core.curadoria import desconto_oferta, preco_centavos
from core.ofertas import formatar_preco
from utils.indicadores_daily import criar_faixa_indicadores
from utils.logger import logger
from views.editorial import criar_destaque, obter_miniatura
from views.embeds import CATEGORIAS, formatar_desconto


NOME_ETIQUETA = "vanilla_daily_preco.png"
NOME_INDICADORES = "vanilla_daily_indicadores.png"
TODAS = "todas"
ATALHOS = {
    "premium": "Premium",
    "vitrine": "Vitrine",
    "hype": "Populares",
    "indies": "Indies",
}


class BotaoCategoria(
    discord.ui.DynamicItem[discord.ui.Button],
    # Os IDs de categoria das mensagens V2 continuam roteáveis.
    template=r"vanilla:daily:v2:(?P<edicao>[0-9a-f]{32}):(?P<categoria>premium|vitrine|hype|indies|todas)",
):
    def __init__(self, edicao_id, categoria, quantidade=None):
        self.edicao_id = edicao_id
        self.categoria = categoria
        estilo = discord.ButtonStyle.secondary
        if categoria == TODAS:
            estilo = discord.ButtonStyle.success
            label = "Explorar todas as ofertas"
            if quantidade is not None:
                label = f"{label} ({quantidade})"
        elif quantidade is not None:
            label = f"{ATALHOS[categoria]} · {quantidade}"
        else:
            label = CATEGORIAS[categoria]["titulo"]

        super().__init__(discord.ui.Button(
            label=label,
            custom_id=f"vanilla:daily:v2:{edicao_id}:{categoria}",
            style=estilo,
        ))

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        botao = cls(match["edicao"], match["categoria"])
        botao.item.label = item.label
        return botao

    async def callback(self, interaction):
        jornal = interaction.client.get_cog("Jornal")
        if jornal is None:
            await interaction.response.send_message(
                "Módulo do jornal indisponível.", ephemeral=True
            )
            return
        await jornal.abrir_categoria(interaction, self.edicao_id, self.categoria)


def adicionar_indicadores(container, jogos):
    total = str(len(jogos))
    jogos_unicos = "jogo único" if len(jogos) == 1 else "jogos únicos"
    desconto = f"{max(map(desconto_oferta, jogos)):g}%"
    menor = min(
        (preco for jogo in jogos if (preco := preco_centavos(jogo)) is not None),
        default=None,
    )
    preco = formatar_preco(menor) if menor is not None else "Indisponível"
    resumo = f"{total} {jogos_unicos} · Maior desconto {desconto} · Menor preço {preco}"
    try:
        imagem = criar_faixa_indicadores(total, desconto, preco)
    except Exception:
        logger.exception("Falha ao gerar indicadores do Vanilla Daily.")
        container.add_item(discord.ui.TextDisplay(resumo))
        return None

    container.add_item(discord.ui.MediaGallery(discord.MediaGalleryItem(
        media=f"attachment://{NOME_INDICADORES}", description=resumo,
    )))
    return imagem


def adicionar_previa(container, categoria, jogo):
    nome = discord.utils.escape_markdown(jogo["titulo"][:150])
    detalhes = [ATALHOS[categoria]]
    nota = jogo.get("nota")
    if nota and (nota != "0%" or jogo.get("popularidade")):
        detalhes.append(f"{nota} de aprovação")
    original = jogo.get("preco_original")
    if original and original != jogo["preco_atual"] and desconto_oferta(jogo) > 0:
        detalhes.append(f"Antes: ~~{original}~~")
    texto = discord.ui.TextDisplay(
        f"**[{nome}]({jogo['link']})**\n"
        f"**{jogo['preco_atual']}** · `{formatar_desconto(jogo)}`\n"
        f"-# {' · '.join(detalhes)}"
    )
    miniatura = obter_miniatura(jogo.get("id"))
    if miniatura:
        container.add_item(discord.ui.Section(
            texto,
            accessory=discord.ui.Thumbnail(media=miniatura, description=f"Capa de {jogo['titulo'][:150]}"),
        ))
    else:
        container.add_item(texto)


class JornalView(discord.ui.LayoutView):
    def __init__(self, edicao_id, titulo, data, categorias, destaque, previas):
        super().__init__(timeout=None)
        container = discord.ui.Container(accent_colour=COR_PRINCIPAL)
        container.add_item(discord.ui.TextDisplay(
            "-# V A N I L L A / DAILY EDITION\n"
            "# The Daily Drop.\n"
            f"**{titulo} · {data}**"
        ))
        jogos = [jogo for selecao in categorias.values() for jogo in selecao]
        self._indicadores = adicionar_indicadores(container, jogos)
        container.add_item(discord.ui.Separator())

        self._imagem_preco = criar_destaque(
            container, destaque, NOME_ETIQUETA, rotulo="ESCOLHA DA EDIÇÃO"
        )

        if previas:
            container.add_item(discord.ui.TextDisplay("### Também nesta edição"))
            for categoria, jogo in previas:
                adicionar_previa(container, categoria, jogo)
            container.add_item(discord.ui.Separator())

        container.add_item(discord.ui.TextDisplay("### Sua próxima aventura começa aqui."))
        container.add_item(discord.ui.ActionRow(BotaoCategoria(edicao_id, TODAS, len(jogos))))
        container.add_item(discord.ui.ActionRow(*(
            BotaoCategoria(edicao_id, categoria, len(selecao))
            for categoria, selecao in categorias.items() if selecao
        )))
        container.add_item(discord.ui.TextDisplay("-# Vanilla Editorial • Steam Brasil"))
        self.add_item(container)

    def criar_anexos(self):
        return [
            discord.File(BytesIO(imagem), filename=nome)
            for nome, imagem in (
                (NOME_ETIQUETA, self._imagem_preco),
                (NOME_INDICADORES, self._indicadores),
            )
            if imagem is not None
        ]
