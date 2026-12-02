"""Gera o PDF da lista de reservas da Festa de Natal a partir de reservas.csv."""
import csv
from datetime import date
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

AQUI = Path(__file__).parent
VERMELHO = colors.HexColor("#B3202A")
VERDE = colors.HexColor("#1E5B3A")
LARANJA = colors.HexColor("#C77700")
VERDE_CLARO = colors.HexColor("#8EE0A0")
LINHAS_EM_BRANCO = 10
NUMEROS = ["adultos", "criancas", "pessoas", "leitao", "bacalhau", "frango"]

with open(AQUI / "reservas.csv", encoding="utf-8") as f:
    linhas = [{k: (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f, delimiter=";")]
reservas = [r for r in linhas if r["confirmado"] == "sim"]
pendentes = [r for r in linhas if r["confirmado"] != "sim"]


def soma(lista, campo):
    return sum(int(r[campo]) for r in lista if r[campo])


def celula(valor, sufixo):
    # O "?" só faz sentido em valores que existem e não são zero
    return valor + sufixo if valor not in ("", "0") else valor


def encomenda_definida(r):
    # Fica definida quando os pratos escolhidos cobrem os menus da reserva
    # (por defeito um por pessoa; a coluna "menus" indica quando são menos)
    pratos = sum(int(r[c]) for c in ("leitao", "bacalhau", "frango") if r[c])
    return pratos > 0 and pratos == int(r.get("menus") or r["pessoas"])


def criar_tabela(lista, cor, cor_linhas, sufixo="", em_branco=0):
    dados = [["Nr.", "Tisch", "Name", "Erwachsene", "Kinder", "Total", "Leitão", "Bacalhau", "Frango", "Menü"]]
    dados += [[str(i), r.get("mesa", ""), r["nome"] + sufixo] + [celula(r[c], sufixo) for c in NUMEROS]
              + [""]
              for i, r in enumerate(lista, 1)]
    dados += [[str(len(lista) + i)] + [""] * 9 for i in range(1, em_branco + 1)]
    # Os totais dos pratos só aparecem quando já há escolhas registadas
    dados.append(["", "", "TOTAL"] + [celula(str(soma(lista, c)), sufixo)
                                  if c in ("adultos", "criancas", "pessoas") or any(r[c] for r in lista) else ""
                                  for c in NUMEROS]
                 + [str(sum(encomenda_definida(r) for r in lista)) + "/" + str(len(lista))])
    tabela = Table(dados, colWidths=[9 * mm, 12 * mm, 39 * mm, 21 * mm, 15 * mm, 15 * mm, 14 * mm, 18 * mm, 15 * mm, 12 * mm],
                   rowHeights=7 * mm, repeatRows=1)
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), cor),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("ALIGN", (2, 0), (2, -1), "LEFT"),
        ("FONTNAME", (1, 1), (1, -1), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, cor_linhas]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#999999")),
        ("LINEBEFORE", (6, 0), (6, -1), 1.5, cor),
        ("BACKGROUND", (0, -1), (-1, -1), cor if sufixo else VERMELHO),
        ("TEXTCOLOR", (0, -1), (-1, -1), colors.white),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("ALIGN", (2, -1), (2, -1), "RIGHT"),
        ("LINEBEFORE", (9, 0), (9, -1), 1.5, cor),
    ] + [("BACKGROUND", (9, i), (9, i), VERDE_CLARO)
         for i, r in enumerate(lista, 1) if encomenda_definida(r)]
      # Nomes compridos ficam com letra mais pequena para caberem na coluna
      + [("FONTSIZE", (2, i), (2, i), 8)
         for i, r in enumerate(lista, 1) if stringWidth(r["nome"] + sufixo, "Helvetica", 10) > 35 * mm]))
    return tabela


total = soma(reservas, "pessoas")
titulo = ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=22, textColor=VERMELHO, alignment=1, leading=26)
sub = ParagraphStyle("s", fontName="Helvetica", fontSize=12, textColor=VERDE, alignment=1, leading=16)
legenda = ParagraphStyle("l", fontName="Helvetica", fontSize=9, textColor=colors.HexColor("#555555"), alignment=1, leading=12)
secao = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=14, textColor=LARANJA, leading=18)

doc = SimpleDocTemplate(str(AQUI / "Reservierungen_Weihnachtsfeier.pdf"), pagesize=A4,
                        topMargin=12 * mm, bottomMargin=12 * mm, leftMargin=18 * mm, rightMargin=18 * mm,
                        title="Weihnachtsfeier – Reservierungen", author="Associação Portuguesa Tuga")
doc.build([
    Paragraph("Weihnachtsfeier – Reservierungen", titulo),
    Spacer(1, 4 * mm),
    Paragraph("Associação Portuguesa Tuga · Samstag, 5. Dezember 2026", sub),
    Spacer(1, 2 * mm),
    Paragraph(f"{len(reservas)} Reservierung{'en' if len(reservas) != 1 else ''} · {total} Person{'en' if total != 1 else ''} bestätigt · aktualisiert am {date.today():%d.%m.%Y}", sub),
    Spacer(1, 2 * mm),
    Paragraph("Menüwahl pro Person: <b>Leitão</b> = Spanferkel · <b>Bacalhau</b> = Stockfisch mit Maisbrotkruste (com broa)"
              " · <b>Frango</b> = Brathähnchen (assado)"
              " · <font backColor='#8EE0A0'>&nbsp;&nbsp;&nbsp;&nbsp;</font> = Menü vollständig bestellt", legenda),
    Spacer(1, 5 * mm),
    criar_tabela(reservas, VERDE, colors.HexColor("#F6EFE6"), em_branco=LINHAS_EM_BRANCO),
] + ([
    Spacer(1, 5 * mm),
    Paragraph("Noch nicht bestätigt (?)", secao),
    Spacer(1, 3 * mm),
    criar_tabela(pendentes, LARANJA, colors.HexColor("#FDF1DE"), sufixo=" ?"),
] if pendentes else []))
