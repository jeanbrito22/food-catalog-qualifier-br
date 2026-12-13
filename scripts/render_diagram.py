"""Redesenha a imagem de um .drawio.svg a partir do XML do draw.io embutido nele.

O arquivo guarda o diagrama duas vezes: o XML editável (atributo `content`) e o desenho SVG que o GitHub
mostra. Quem edita só o XML precisa rodar este script, senão a imagem fica desatualizada.
Ele não decide o que o diagrama mostra: caixas e setas são editadas no draw.io ou no XML.

Desenha só o que o projeto usa (caixas retangulares, setas retas ou com pontos intermediários e rótulos).
Uso, na raiz do repositório: python scripts/render_diagram.py [caminho.drawio.svg]
"""

import base64
import html
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

DEFAULT_PATH = Path(__file__).resolve().parents[1] / "docs" / "diagrams" / "arquitetura.drawio.svg"


def load_mxfile(path):
    mxfile = ET.fromstring(ET.parse(path).getroot().attrib["content"])
    diagram = mxfile.find("diagram")
    # O draw.io pode salvar o diagrama comprimido (deflate + base64) em vez de XML legível.
    if len(diagram) == 0:
        raw = zlib.decompress(base64.b64decode(diagram.text), -15).decode()
        diagram.text = None
        diagram.append(ET.fromstring(urllib.parse.unquote(raw)))
    return mxfile


def style_of(cell):
    return dict(p.split("=", 1) for p in cell.get("style", "").split(";") if "=" in p)


def point(element):
    return float(element.get("x", 0)), float(element.get("y", 0))


def rect_of(cell):
    g = cell.find("mxGeometry")
    return [float(g.get(k, 0)) for k in ("x", "y", "width", "height")]


def lines_of(value):
    parts = re.split(r"<br\s*/?>", value)
    return [html.unescape(re.sub(r"<[^>]+>", "", p)) for p in parts]


def anchor(box, style, prefix, other):
    """Ponto da caixa onde a seta encosta."""
    x, y, w, h = rect_of(box)
    if f"{prefix}X" in style:
        return x + w * float(style[f"{prefix}X"]), y + h * float(style[f"{prefix}Y"])
    # Sem ponto fixo no estilo: escolhe o lado virado para a outra ponta, para a seta não sumir sob a caixa.
    ox, oy, ow, oh = rect_of(other) if other is not None else (x, y, w, h)
    dx, dy = (ox + ow / 2) - (x + w / 2), (oy + oh / 2) - (y + h / 2)
    if abs(dx) >= abs(dy):
        return x + (w if dx > 0 else 0), y + h / 2
    return x + w / 2, y + (h if dy > 0 else 0)


def edge_points(cell, cells):
    style = style_of(cell)
    geometry = cell.find("mxGeometry")
    source, target = cells.get(cell.get("source")), cells.get(cell.get("target"))
    ends = []
    for box, other, prefix, name in ((source, target, "exit", "sourcePoint"), (target, source, "entry", "targetPoint")):
        if box is not None:
            ends.append(anchor(box, style, prefix, other))
        else:
            ends.append(point(geometry.find(f"mxPoint[@as='{name}']")))
    way = [point(p) for p in geometry.findall("Array/mxPoint")]
    return [ends[0], *way, ends[1]]


def draw(mxfile):
    cells = {c.get("id"): c for c in mxfile.iter("mxCell")}
    boxes = [c for c in cells.values() if c.get("vertex")]
    arrows, labels, shapes = [], [], []
    extents = []

    for cell in cells.values():
        if not cell.get("edge"):
            continue
        points = edge_points(cell, cells)
        extents += points
        dash = ' stroke-dasharray="6 4"' if style_of(cell).get("dashed") == "1" else ""
        coords = " ".join(f"{x:g},{y:g}" for x, y in points)
        arrows.append(f'<polyline points="{coords}" fill="none" stroke="#333"{dash} marker-end="url(#s)"/>')
        if cell.get("value"):
            # Com desvio, o trecho do meio é o mais longo: o rótulo vai nele.
            a, b = (points[1], points[2]) if len(points) > 2 else (points[0], points[1])
            text = " ".join(lines_of(cell.get("value")))
            labels.append(f'<text x="{(a[0] + b[0]) / 2:g}" y="{(a[1] + b[1]) / 2 - 6:g}" text-anchor="middle" '
                          f'font-size="11" paint-order="stroke" stroke="#fff" stroke-width="4">'
                          f'{html.escape(text)}</text>')

    for cell in boxes:
        style = style_of(cell)
        x, y, w, h = rect_of(cell)
        extents.append((x + w, y + h))
        dash = ' stroke-dasharray="6 4"' if style.get("dashed") == "1" else ""
        shapes.append(f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="8" '
                      f'fill="{style.get("fillColor", "#FFFFFF")}" stroke="#333"{dash}/>')
        lines = lines_of(cell.get("value", ""))
        for i, line in enumerate(lines):
            ty = y + h / 2 + 5 + (i - (len(lines) - 1) / 2) * 17
            shapes.append(f'<text x="{x + w / 2:g}" y="{ty:g}" text-anchor="middle">{html.escape(line)}</text>')

    width = int(max(x for x, _ in extents)) + 30
    height = int(max(y for _, y in extents)) + 60
    content = html.escape(ET.tostring(mxfile, encoding="unicode"), quote=True)
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" font-family="Helvetica, Arial, sans-serif" font-size="14" '
            f"content='{content}'>")
    body = [f'<rect width="{width}" height="{height}" fill="#FFFFFF"/>',
            '<defs><marker id="s" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
            'orient="auto"><path d="M0 0L10 5L0 10z" fill="#333"/></marker></defs>']
    # Rótulos por último para ficarem por cima das linhas e caixas.
    return head + "\n" + "\n".join(body + arrows + shapes + labels) + "\n</svg>\n"


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PATH
    mxfile = load_mxfile(path)
    result = draw(mxfile)
    ET.fromstring(result)  # falha antes de gravar se o SVG sair inválido
    path.write_text(result, encoding="utf-8", newline="\n")
    print(f"{path.name}: imagem redesenhada")


if __name__ == "__main__":
    main()
