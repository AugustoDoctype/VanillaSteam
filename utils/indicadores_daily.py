from io import BytesIO

from PIL import Image, ImageDraw

from utils.preco_tag import (
    BORDA,
    FUNDO,
    LARGURA,
    TEXTO_LABEL,
    VERDE_TEXTO,
    ajustar_fonte,
)


def criar_faixa_indicadores(total, desconto, preco):
    altura = 186
    imagem = Image.new("RGBA", (LARGURA, altura))
    draw = ImageDraw.Draw(imagem)
    draw.rounded_rectangle(
        (1, 1, LARGURA - 2, altura - 2), radius=18, fill=FUNDO, outline=BORDA, width=3
    )

    colunas = (
        (total, "JOGOS ÚNICOS", "#FFFFFF"),
        (desconto, "MAIOR DESCONTO", VERDE_TEXTO),
        (preco, "MENOR PREÇO", "#66C0F4"),
    )
    largura_coluna = LARGURA / len(colunas)
    for indice, (valor, legenda, cor) in enumerate(colunas):
        centro = round((indice + 0.5) * largura_coluna)
        if indice:
            x = round(indice * largura_coluna)
            draw.line((x, 34, x, altura - 34), fill=BORDA, width=3)
        limite = largura_coluna - 32
        draw.text(
            (centro, 70), valor, fill=cor, anchor="mm",
            font=ajustar_fonte(draw, valor, 54, limite, True),
        )
        draw.text(
            (centro, 129), legenda, fill=TEXTO_LABEL, anchor="mm",
            font=ajustar_fonte(draw, legenda, 22, limite),
        )

    buffer = BytesIO()
    imagem.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()
