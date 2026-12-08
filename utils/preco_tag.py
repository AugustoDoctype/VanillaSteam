
from io import BytesIO
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont


LARGURA = 880
ALTURA = 200

FUNDO = "#1B2838"
BORDA = "#2A475E"
VERDE_FUNDO = "#4C6B22"
VERDE_TEXTO = "#BEEE11"
TEXTO_SECUNDARIO = "#8F98A0"
TEXTO_LABEL = "#C7D5E0"


@lru_cache(maxsize=16)
def carregar_fonte(tamanho, bold=False):
    nome = (
        "DejaVuSans-Bold.ttf"
        if bold else "DejaVuSans.ttf"
    )

    caminhos = [
        nome,
        f"/usr/share/fonts/truetype/dejavu/{nome}",
    ]

    for caminho in caminhos:
        try:
            return ImageFont.truetype(
                caminho, tamanho
            )
        except OSError:
            continue

    return ImageFont.load_default(size=tamanho)


def ajustar_fonte(draw, texto, tamanho, limite, bold=False):
    while tamanho > 12:
        fonte = carregar_fonte(tamanho, bold)

        if draw.textlength(texto, font=fonte) <= limite:
            return fonte

        tamanho -= 2

    return carregar_fonte(12, bold)


@lru_cache(maxsize=256)
def criar_tag_preco(
    preco_atual,
    preco_original,
    desconto,
):
    img = Image.new(
        "RGBA",
        (LARGURA, ALTURA),
        (0, 0, 0, 0),
    )

    draw = ImageDraw.Draw(img)

    # Fundo principal
    draw.rounded_rectangle(
        (0, 0, LARGURA - 1, ALTURA - 1),
        radius=18,
        fill=FUNDO,
    )

    # Bloco do desconto
    draw.rounded_rectangle(
        (0, 0, 250, ALTURA - 1),
        radius=18,
        fill=VERDE_FUNDO,
    )

    draw.rectangle(
        (230, 0, 250, ALTURA - 1),
        fill=VERDE_FUNDO,
    )

    # Borda externa
    draw.rounded_rectangle(
        (1, 1, LARGURA - 2, ALTURA - 2),
        radius=18,
        outline=BORDA,
        width=3,
    )

    fonte_desconto = ajustar_fonte(
        draw, desconto, 76, 220, True
    )

    fonte_atual = ajustar_fonte(
        draw, preco_atual, 72, 550, True
    )

    fonte_original = ajustar_fonte(
        draw, preco_original, 32, 230
    )

    fonte_label = carregar_fonte(24)

    # Desconto centralizado
    draw.text(
        (125, 100),
        desconto,
        font=fonte_desconto,
        fill=VERDE_TEXTO,
        anchor="mm",
    )

    # Identidade editorial
    draw.text(
        (285, 30),
        "OFERTA EM DESTAQUE",
        font=fonte_label,
        fill=TEXTO_LABEL,
    )

    # Preço atual
    draw.text(
        (285, 132),
        preco_atual,
        font=fonte_atual,
        fill=VERDE_TEXTO,
        anchor="lm",
    )

    # Preço original
    x, y = 840, 45

    draw.text(
        (x, y),
        preco_original,
        font=fonte_original,
        fill=TEXTO_SECUNDARIO,
        anchor="rm",
    )

    bbox = draw.textbbox(
        (x, y),
        preco_original,
        font=fonte_original,
        anchor="rm",
    )

    linha_y = (bbox[1] + bbox[3]) // 2

    draw.line(
        (bbox[0], linha_y, bbox[2], linha_y),
        fill=TEXTO_SECUNDARIO,
        width=3,
    )

    # Gerar PNG diretamente na memória
    buffer = BytesIO()

    img.save(
        buffer,
        format="PNG",
        optimize=True,
    )

    return buffer.getvalue()
