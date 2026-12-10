"""Gera DOCX e HTML (para PDF) a partir dos arquivos .md desta pasta.

Dentro do texto, a linha {{trecho:arquivo.py:nome}} é trocada pelo código real da função ou classe.
Uso: python docs/gerar_documentos.py   (precisa de python-docx)
"""
import ast
import html
import re
from pathlib import Path

from docx import Document
from docx.shared import Cm, Pt, RGBColor

DOCS = Path(__file__).resolve().parent
BACKEND = DOCS.parent / "backend"
SAIDA = DOCS / "entrega"


def trecho(arquivo: str, nome: str) -> list[str]:
    caminho = BACKEND / arquivo
    if not caminho.exists():
        caminho, arquivo = BACKEND / "services" / arquivo, "services/" + arquivo
    fonte = caminho.read_text(encoding="utf-8")
    for no in ast.walk(ast.parse(fonte)):
        if getattr(no, "name", None) == nome:
            inicio = min([d.lineno for d in no.decorator_list] + [no.lineno])
            linhas = fonte.splitlines()[inicio - 1:no.end_lineno]
            return [f"# backend/{arquivo} -> {nome}"] + linhas
    raise SystemExit(f"Trecho não encontrado: {arquivo}:{nome}")


def blocos(texto: str):
    """Devolve (tipo, conteúdo): titulo, paragrafo, item, codigo, tabela, imagem, quebra."""
    texto = re.sub(r"\{\{incluir:([\w.-]+)\}\}", lambda m: (DOCS / m[1]).read_text(encoding="utf-8"), texto)
    linhas = texto.splitlines()
    i = 0
    while i < len(linhas):
        linha = linhas[i]
        if linha.startswith("```"):
            fim = next(j for j in range(i + 1, len(linhas)) if linhas[j].startswith("```"))
            yield "codigo", linhas[i + 1:fim]
            i = fim
        elif m := re.match(r"\{\{trecho:([^:]+):(\w+)\}\}", linha):
            yield "codigo", trecho(m[1], m[2])
        elif m := re.match(r"!\[(.*)\]\((.*)\)", linha):
            yield "imagem", (m[1], DOCS / m[2])
        elif m := re.match(r"(#{1,3}) (.*)", linha):
            yield "titulo", (len(m[1]), m[2])
        elif linha.startswith("|"):
            tabela = []
            while i < len(linhas) and linhas[i].startswith("|"):
                if not re.fullmatch(r"[|\s:-]+", linhas[i]):
                    tabela.append([c.strip() for c in linhas[i].strip("|").split("|")])
                i += 1
            yield "tabela", tabela
            continue
        elif linha.startswith("- "):
            yield "item", linha[2:]
        elif linha == "---":
            yield "quebra", None
        elif linha.strip():
            yield "paragrafo", linha
        i += 1


def partes(texto: str):
    """Separa **negrito** do texto comum."""
    for n, pedaco in enumerate(re.split(r"\*\*", texto.replace("`", ""))):
        if pedaco:
            yield pedaco, n % 2 == 1


def para_docx(texto: str, destino: Path) -> None:
    doc = Document()
    secao = doc.sections[0]
    secao.page_height, secao.page_width = Cm(29.7), Cm(21)
    secao.left_margin = secao.top_margin = Cm(3)
    secao.right_margin = secao.bottom_margin = Cm(2)
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(11)

    def escrever(paragrafo, conteudo):
        for pedaco, negrito in partes(conteudo):
            paragrafo.add_run(pedaco).bold = negrito

    for tipo, valor in blocos(texto):
        if tipo == "titulo":
            doc.add_heading(valor[1], level=valor[0] - 1)
        elif tipo == "paragrafo":
            escrever(doc.add_paragraph(), valor)
        elif tipo == "item":
            escrever(doc.add_paragraph(style="List Bullet"), valor)
        elif tipo == "codigo":
            run = doc.add_paragraph().add_run("\n".join(valor))
            run.font.name, run.font.size = "Consolas", Pt(8)
            run.font.color.rgb = RGBColor(0x1F, 0x2A, 0x44)
        elif tipo == "tabela":
            tabela = doc.add_table(rows=len(valor), cols=len(valor[0]), style="Light Grid Accent 1")
            for y, linha in enumerate(valor):
                for x, celula in enumerate(linha[:len(valor[0])]):
                    tabela.cell(y, x).text = celula.replace("**", "").replace("`", "")
        elif tipo == "imagem" and valor[1].exists():
            doc.add_picture(str(valor[1]), width=Cm(15.5))
            doc.add_paragraph(valor[0])
        elif tipo == "quebra":
            doc.add_page_break()
    doc.save(destino)


def para_html(texto: str, destino: Path) -> None:
    def rico(s):
        return "".join(f"<b>{html.escape(p)}</b>" if n else html.escape(p) for p, n in partes(s))

    saida = ["<!doctype html><meta charset='utf-8'><style>@page{size:A4;margin:2cm}"
             "body{font:11pt Calibri,Arial;line-height:1.45;color:#111}h1,h2,h3{color:#1f2a44;page-break-after:avoid}"
             "pre{background:#f3f4f8;padding:8px;font:8pt Consolas;white-space:pre-wrap}"
             "table{border-collapse:collapse;width:100%;font-size:9.5pt}td{border:1px solid #999;padding:3px 6px}"
             "tr:first-child td{font-weight:bold;background:#e8eaf2}img{max-width:100%;border:1px solid #ccc}"
             ".q{page-break-after:always}</style>"]
    for tipo, valor in blocos(texto):
        if tipo == "titulo":
            saida.append(f"<h{valor[0]}>{rico(valor[1])}</h{valor[0]}>")
        elif tipo == "paragrafo":
            saida.append(f"<p>{rico(valor)}</p>")
        elif tipo == "item":
            saida.append(f"<ul style='margin:2px 0'><li>{rico(valor)}</li></ul>")
        elif tipo == "codigo":
            saida.append("<pre>" + html.escape("\n".join(valor)) + "</pre>")
        elif tipo == "tabela":
            corpo = "".join("<tr>" + "".join(f"<td>{rico(c)}</td>" for c in l) + "</tr>" for l in valor)
            saida.append(f"<table>{corpo}</table>")
        elif tipo == "imagem" and valor[1].exists():
            saida.append(f"<p><img src='{valor[1].relative_to(DOCS).as_posix()}'><br>{rico(valor[0])}</p>")
        elif tipo == "quebra":
            saida.append("<div class='q'></div>")
    destino.write_text("\n".join(saida), encoding="utf-8")


if __name__ == "__main__":
    SAIDA.mkdir(exist_ok=True)
    for fonte, nome in (("documentacao.md", "Ingresso-Facil-Documentacao"),
                        ("estudo.md", "Ingresso-Facil-Estudo-e-Arguicao")):
        texto = (DOCS / fonte).read_text(encoding="utf-8")
        para_docx(texto, SAIDA / f"{nome}.docx")
        # O HTML fica em docs/ para as imagens relativas funcionarem
        para_html(texto, DOCS / f"{nome}.html")
        print("ok", nome)
