from io import BytesIO

import discord

from config import COR_PRINCIPAL
from core.ofertas import formatar_preco
from utils.logger import logger
from utils.preco_tag import criar_tag_preco


NOME_ETIQUETA = "vanilla_busca_preco.png"


class BuscaView(discord.ui.LayoutView):
    def __init__(self, app_id, titulo, capa, gratuito, preco, minima, alternativas):
        super().__init__(timeout=None)
        container = discord.ui.Container(accent_colour=COR_PRINCIPAL)
        nome = discord.utils.escape_markdown(titulo[:256])
        container.add_item(discord.ui.TextDisplay(
            f"-# V A N I L L A / EDITORIAL · STEAM BRASIL\n## {nome}"
        ))
        if capa:
            container.add_item(discord.ui.MediaGallery(discord.MediaGalleryItem(
                media=capa, description=f"Capa de {titulo[:256]}",
            )))

        self._etiqueta = self.adicionar_preco(container, gratuito, preco)
        if minima or alternativas:
            container.add_item(discord.ui.Separator())
        if minima:
            container.add_item(discord.ui.TextDisplay(minima))
        if alternativas:
            container.add_item(discord.ui.TextDisplay(alternativas))

        container.add_item(discord.ui.ActionRow(discord.ui.Button(
            label="Ver na Steam",
            style=discord.ButtonStyle.link,
            url=f"https://store.steampowered.com/app/{app_id}",
        )))
        self.add_item(container)

    def adicionar_preco(self, container, gratuito, preco):
        etiqueta = None
        if gratuito:
            texto = "**Gratuito na Steam** · Free-to-Play"
        elif not isinstance(preco, dict) or preco.get("currency") != "BRL":
            texto = "**Steam Brasil** · Preço regional indisponível"
        else:
            atual = preco.get("final_formatted") or formatar_preco(preco["final"])
            desconto = int(preco.get("discount_percent", 0))
            if desconto > 0:
                original = preco.get("initial_formatted") or formatar_preco(preco["initial"])
                desconto_fmt = f"-{desconto}%"
                texto = f"**{atual}** · `{desconto_fmt}` · Antes: ~~{original}~~"
                try:
                    etiqueta = criar_tag_preco(atual, original, desconto_fmt)
                except Exception:
                    logger.exception("Falha ao gerar etiqueta de preço da busca.")
            else:
                texto = f"**{atual}** · Preço regular"

        if etiqueta is None:
            container.add_item(discord.ui.TextDisplay(texto))
        else:
            container.add_item(discord.ui.MediaGallery(discord.MediaGalleryItem(
                media=f"attachment://{NOME_ETIQUETA}",
                description=f"Preço promocional: {atual}. Desconto: {desconto_fmt}. Antes: {original}.",
            )))
        return etiqueta

    def criar_anexos(self):
        if self._etiqueta is None:
            return []
        return [discord.File(BytesIO(self._etiqueta), filename=NOME_ETIQUETA)]
