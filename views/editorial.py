from asyncio import Lock
from io import BytesIO

import discord

from utils.logger import logger
from utils.preco_tag import criar_tag_preco
from views.embeds import CATEGORIAS, formatar_desconto, obter_capa


PREFIXO_ETIQUETA = "vanilla_preco_pagina_"


def obter_miniatura(app_id):
    if not app_id:
        return None

    return (
        "https://cdn.akamai.steamstatic.com/"
        f"steam/apps/{app_id}/library_600x900.jpg"
    )


def criar_destaque(
    container, jogo, nome_etiqueta, indice=None, *, rotulo="DESTAQUE DA SELEÇÃO"
):
    nome = discord.utils.escape_markdown(
        jogo["titulo"][:150]
    )

    capa = obter_capa(jogo.get("id"))

    atual = jogo["preco_atual"]
    original = jogo["preco_original"]
    desconto = formatar_desconto(jogo)
    link = jogo["link"]

    if capa:
        container.add_item(
            discord.ui.MediaGallery(
                discord.MediaGalleryItem(
                    media=capa, description=f"Capa de {jogo['titulo'][:150]}"
                )
            )
        )

    prefixo = f"{indice + 1:02d} · " if indice is not None else ""
    container.add_item(
        discord.ui.TextDisplay(
            f"-# {rotulo}\n"
            f"## {prefixo}[{nome}]({link})"
        )
    )

    imagem_preco = None
    try:
        imagem_preco = criar_tag_preco(atual, original, desconto)
    except Exception:
        logger.exception("Falha ao gerar etiqueta de preço.")

    if imagem_preco is not None:
        container.add_item(
            discord.ui.MediaGallery(
                discord.MediaGalleryItem(
                    media=f"attachment://{nome_etiqueta}",
                    description=(
                        f"Preço atual: {atual}. "
                        f"Desconto: {desconto}. "
                        f"Preço original: {original}."
                    ),
                )
            )
        )

    else:
        # Fallback caso o Pillow falhe
        container.add_item(
            discord.ui.TextDisplay(
                f"## {atual}\n"
                f"`{desconto}` · "
                f"Antes: ~~{original}~~"
            )
        )

    if jogo.get("nota"):
        container.add_item(
            discord.ui.TextDisplay(
                f"-# {jogo['nota']} "
                "de aprovação na Steam"
            )
        )

    container.add_item(
        discord.ui.ActionRow(
            discord.ui.Button(
                label="Ver na Steam",
                style=discord.ButtonStyle.link,
                url=link,
            )
        )
    )

    container.add_item(
        discord.ui.Separator()
    )
    return imagem_preco


class EditorialView(discord.ui.LayoutView):

    def __init__(
        self,
        jogos,
        autor_id,
        categoria="premium",
        *,
        titulo=None,
    ):
        super().__init__(timeout=300)

        self.jogos = jogos
        self.autor_id = autor_id
        self.categoria = categoria
        self.titulo = titulo

        self.pagina = 0
        self.por_pagina = 5
        self.message = None
        self.expirado = False

        self._imagem_preco = None
        self._navegacao = Lock()

        self.total_paginas = max(
            1,
            (len(jogos) + self.por_pagina - 1)
            // self.por_pagina,
        )

        self.renderizar()

    @property
    def nome_etiqueta(self):
        return f"{PREFIXO_ETIQUETA}{self.pagina + 1}.png"

    def criar_anexos(self, anexos_existentes=()):
        anexos = [
            anexo for anexo in anexos_existentes
            if not anexo.filename.startswith(PREFIXO_ETIQUETA)
        ]
        if self._imagem_preco is not None:
            anexos.append(
                discord.File(BytesIO(self._imagem_preco), filename=self.nome_etiqueta)
            )
        return anexos

    def criar_cabecalho(self, container):
        estilo = CATEGORIAS.get(
            self.categoria,
            CATEGORIAS["premium"],
        )

        titulo = self.titulo or estilo["titulo"]
        container.add_item(
            discord.ui.TextDisplay(
                "-# V A N I L L A / EDITORIAL\n"
                f"# {titulo}\n"
                f"-# {len(self.jogos)} ofertas selecionadas"
                " • Steam Brasil"
            )
        )

        container.add_item(
            discord.ui.Separator()
        )

    def criar_oferta(self, container, jogo, indice):
        nome = discord.utils.escape_markdown(
            jogo["titulo"][:150]
        )

        capa = obter_miniatura(jogo.get("id"))

        atual = jogo["preco_atual"]
        original = jogo["preco_original"]
        desconto = formatar_desconto(jogo)
        link = jogo["link"]

        texto = (
            f"**{indice + 1:02d} · "
            f"[{nome}]({link})**\n"
            f"**{atual}** · `{desconto}`\n"
            f"-# Antes: ~~{original}~~"
        )

        if jogo.get("nota"):
            texto += (
                f"\n-# {jogo['nota']} de aprovação"
            )

        if capa:
            container.add_item(
                discord.ui.Section(
                    discord.ui.TextDisplay(texto),
                    accessory=discord.ui.Thumbnail(
                        media=capa
                    ),
                )
            )

        else:
            container.add_item(
                discord.ui.TextDisplay(texto)
            )

        container.add_item(
            discord.ui.Separator()
        )

    def criar_rodape(self, container):
        container.add_item(
            discord.ui.TextDisplay(
                "-# VANILLA EDITORIAL • STEAM BRASIL\n"
                f"-# Página {self.pagina + 1} "
                f"de {self.total_paginas}"
            )
        )

        # Não exibe navegação quando há
        # somente uma página.
        if self.total_paginas <= 1:
            return

        anterior = discord.ui.Button(
            label="Anterior",
            style=discord.ButtonStyle.secondary,
            disabled=(
                self.pagina == 0
                or self.expirado
            ),
        )

        indicador = discord.ui.Button(
            label=(
                f"{self.pagina + 1} / "
                f"{self.total_paginas}"
            ),
            style=discord.ButtonStyle.secondary,
            disabled=True,
        )

        proximo = discord.ui.Button(
            label="Próxima",
            style=discord.ButtonStyle.primary,
            disabled=(
                self.pagina >= self.total_paginas - 1
                or self.expirado
            ),
        )

        anterior.callback = self.pagina_anterior
        proximo.callback = self.proxima_pagina

        container.add_item(
            discord.ui.ActionRow(
                anterior,
                indicador,
                proximo,
            )
        )

    def renderizar(self):
        self.clear_items()
        self._imagem_preco = None

        estilo = CATEGORIAS.get(
            self.categoria,
            CATEGORIAS["premium"],
        )

        container = discord.ui.Container(
            accent_colour=estilo["cor"]
        )

        self.criar_cabecalho(container)

        if not self.jogos:
            container.add_item(
                discord.ui.TextDisplay(
                    "Nenhuma oferta disponível."
                )
            )

            self.add_item(container)
            return

        inicio = self.pagina * self.por_pagina
        destaque, *ofertas = self.jogos[inicio:inicio + self.por_pagina]
        self._imagem_preco = criar_destaque(
            container, destaque, self.nome_etiqueta, inicio
        )

        for indice, jogo in enumerate(ofertas, start=inicio + 1):
            self.criar_oferta(container, jogo, indice)

        self.criar_rodape(container)

        self.add_item(container)

    async def interaction_check(self, interaction):
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message(
                "Esta seleção pertence a outro usuário.",
                ephemeral=True,
            )

            return False

        return True

    async def pagina_anterior(self, interaction):
        await self.mudar_pagina(interaction, -1)

    async def proxima_pagina(self, interaction):
        await self.mudar_pagina(interaction, 1)

    async def mudar_pagina(self, interaction, direcao):
        async with self._navegacao:
            pagina_anterior = self.pagina
            destino = pagina_anterior + direcao

            if self.expirado or not 0 <= destino < self.total_paginas:
                await interaction.response.defer()
                return

            itens_anteriores = self.children
            imagem_anterior = self._imagem_preco
            self.pagina = destino
            try:
                self.renderizar()
                await interaction.response.edit_message(
                    view=self,
                    attachments=self.criar_anexos(interaction.message.attachments),
                )
            except Exception:
                self.pagina = pagina_anterior
                self._imagem_preco = imagem_anterior
                self.clear_items()
                for item in itens_anteriores:
                    self.add_item(item)
                raise

    async def on_timeout(self):
        async with self._navegacao:
            self.expirado = True
            for item in self.walk_children():
                if isinstance(item, discord.ui.Button) and item.url is None:
                    item.disabled = True

            if self.message:
                try:
                    await self.message.edit(view=self)
                except discord.HTTPException:
                    logger.warning("Não foi possível atualizar o painel expirado.")
