
import discord

from views.embeds import (
    criar_embed_ofertas,
    criar_embed_detalhes,
)


class MenuOfertas(discord.ui.Select):

    def __init__(self, jogos):
        self.jogos = jogos[:20]

        opcoes = [
            discord.SelectOption(
                label=f"{i + 1}. {jogo['titulo']}"[:100],
                description=(
                    f"{jogo['preco_atual']} | "
                    f"{jogo['desconto_fmt']} OFF"
                )[:100],
                value=str(i),
                emoji="🎮",
            )
            for i, jogo in enumerate(self.jogos)
        ]

        super().__init__(
            placeholder="Selecione um jogo",
            min_values=1,
            max_values=1,
            options=opcoes,
        )

    async def callback(self, interaction):
        jogo = self.jogos[int(self.values[0])]

        await interaction.response.edit_message(
            embed=criar_embed_detalhes(jogo),
            view=self.view,
        )


class PainelOfertasView(discord.ui.View):

    def __init__(self, jogos, autor_id, categoria="premium"):
        super().__init__(timeout=180)

        self.jogos = jogos
        self.autor_id = autor_id
        self.categoria = categoria
        self.message = None

        if jogos:
            self.add_item(MenuOfertas(jogos))

    async def interaction_check(self, interaction):
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message(
                "Este painel pertence a outro usuário.",
                ephemeral=True,
            )
            return False

        return True

    @discord.ui.button(
        label="Voltar às ofertas",
        style=discord.ButtonStyle.secondary,
        emoji="↩️",
        row=1,
    )
    async def voltar(self, interaction, button):
        await interaction.response.edit_message(
            embed=criar_embed_ofertas(
                self.jogos,
                self.categoria,
            ),
            view=self,
        )

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True

        if self.message:
            try:
                await self.message.edit(view=self)
            except discord.HTTPException:
                pass
