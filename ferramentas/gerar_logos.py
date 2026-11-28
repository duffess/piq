"""Gera os logos do piq. em SVG, com as letras convertidas em curvas.

Uso (de dentro de marca-piq/):
    python -I ferramentas/gerar_logos.py fontes/Unbounded[wght].ttf logo

Fonte: Unbounded variável, instância no peso 800.
Cada arquivo sai com um caminho só por cor, sem depender de fonte instalada.
"""
import io
import sys
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

PESO = 800
TRACKING = -40          # unidades (em = 1000): espaço apertado entre letras
MARGEM = 0.10           # respiro em volta, em fração da altura do x

PAPEL = "#F2F1EA"
TINTA = "#121211"
ACIDO = "#C8FF2E"


def carregar(caminho):
    fonte = TTFont(caminho)
    fonte = instantiateVariableFont(fonte, {"wght": PESO}, inplace=False)
    buf = io.BytesIO()
    fonte.save(buf)
    buf.seek(0)
    return TTFont(buf)


def desenhar(fonte, texto):
    """Devolve [(caractere, path_d)] e a caixa (xmin, ymin, xmax, ymax) em coordenadas SVG (y para baixo)."""
    gs = fonte.getGlyphSet()
    cmap = fonte.getBestCmap()
    x = 0
    partes = []
    caixa = [1e9, 1e9, -1e9, -1e9]
    for i, ch in enumerate(texto):
        nome = cmap[ord(ch)]
        g = gs[nome]
        pen = SVGPathPen(gs)
        # espelha o eixo y (fonte: y para cima; SVG: y para baixo) e desloca no x
        g.draw(TransformPen(pen, (1, 0, 0, -1, x, 0)))
        bp = BoundsPen(gs)
        g.draw(TransformPen(bp, (1, 0, 0, -1, x, 0)))
        if bp.bounds:
            b = bp.bounds
            caixa = [min(caixa[0], b[0]), min(caixa[1], b[1]), max(caixa[2], b[2]), max(caixa[3], b[3])]
        partes.append((ch, pen.getCommands()))
        x += g.width + (TRACKING if i < len(texto) - 1 else 0)
    return partes, caixa


def svg(partes, caixa, cor_letras, cor_ponto, titulo, xh):
    m = xh * MARGEM
    x0, y0 = caixa[0] - m, caixa[1] - m
    w, h = caixa[2] - caixa[0] + 2 * m, caixa[3] - caixa[1] + 2 * m
    letras = " ".join(d for ch, d in partes if ch != ".")
    ponto = " ".join(d for ch, d in partes if ch == ".")
    corpo = []
    if cor_letras == cor_ponto:
        corpo.append(f'<path fill="{cor_letras}" d="{letras} {ponto}"/>')
    else:
        corpo.append(f'<path fill="{cor_letras}" d="{letras}"/>')
        if ponto:
            corpo.append(f'<path fill="{cor_ponto}" d="{ponto}"/>')
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:.0f} {y0:.0f} {w:.0f} {h:.0f}" '
        f'role="img" aria-label="{titulo}">\n<title>{titulo}</title>\n' + "\n".join(corpo) + "\n</svg>\n"
    )


def selo(fonte, texto, tam, fundo, cor_letras, cor_ponto, redondo, titulo, escala=0.56):
    """Símbolo centrado num quadro (perfil, favicon, ícone)."""
    partes, cx = desenhar(fonte, texto)
    gw, gh = cx[2] - cx[0], cx[3] - cx[1]
    alvo = tam * escala
    s = alvo / max(gw, gh)
    tx = tam / 2 - (cx[0] + gw / 2) * s
    ty = tam / 2 - (cx[1] + gh / 2) * s
    forma = (f'<circle cx="{tam/2}" cy="{tam/2}" r="{tam/2}" fill="{fundo}"/>' if redondo
             else f'<rect width="{tam}" height="{tam}" rx="{tam*0.18:.2f}" fill="{fundo}"/>')
    letras = " ".join(d for ch, d in partes if ch != ".")
    ponto = " ".join(d for ch, d in partes if ch == ".")
    g = f'<g transform="translate({tx:.2f} {ty:.2f}) scale({s:.5f})">'
    g += f'<path fill="{cor_letras}" d="{letras}"/>'
    if ponto:
        g += f'<path fill="{cor_ponto}" d="{ponto}"/>'
    g += "</g>"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {tam} {tam}" role="img" aria-label="{titulo}">'
            f'<title>{titulo}</title>{forma}{g}</svg>\n')


def main():
    fonte_path, saida = sys.argv[1], Path(sys.argv[2])
    saida.mkdir(parents=True, exist_ok=True)
    fonte = carregar(fonte_path)
    xh = fonte["OS/2"].sxHeight

    for texto, base in (("piq.", "piq"), ("p.", "p")):
        partes, caixa = desenhar(fonte, texto)
        versoes = {
            f"{base}-tinta.svg": (TINTA, TINTA),             # fundo claro (papel) e fundo ácido
            f"{base}-papel.svg": (PAPEL, PAPEL),             # fundo escuro, uma cor
            f"{base}-cor-escuro.svg": (PAPEL, ACIDO),        # fundo tinta: ponto ácido
            f"{base}-uma-cor.svg": ("currentColor", "currentColor"),  # para código: herda a cor do texto
        }
        for nome, (cl, cp) in versoes.items():
            (saida / nome).write_text(svg(partes, caixa, cl, cp, texto, xh), encoding="utf-8")

    (saida / "perfil-instagram.svg").write_text(
        selo(fonte, "p.", 1080, TINTA, PAPEL, ACIDO, True, "piq. — foto de perfil"), encoding="utf-8")
    (saida / "favicon.svg").write_text(
        selo(fonte, "p.", 32, TINTA, ACIDO, ACIDO, False, "piq.", escala=0.66), encoding="utf-8")
    (saida / "icone-acido.svg").write_text(
        selo(fonte, "p.", 512, ACIDO, TINTA, TINTA, False, "piq."), encoding="utf-8")
    print("ok:", sorted(p.name for p in saida.iterdir()))


if __name__ == "__main__":
    main()
