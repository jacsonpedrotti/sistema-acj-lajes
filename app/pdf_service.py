from __future__ import annotations

import io
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.cnpj_service import formatar_documento
from app.config import ASSETS_DIR, CORES, EMPRESA
from app.products import guess_unidade

_FONTS_READY = False


def _register_fonts() -> None:
    global _FONTS_READY
    if _FONTS_READY:
        return
    regular = ASSETS_DIR / "Roboto-Regular.ttf"
    bold = ASSETS_DIR / "Roboto-Bold.ttf"
    if regular.exists() and bold.exists():
        pdfmetrics.registerFont(TTFont("Roboto", str(regular)))
        pdfmetrics.registerFont(TTFont("Roboto-Bold", str(bold)))
    _FONTS_READY = True


def _hex(cor: str) -> colors.Color:
    return colors.HexColor(cor)


def _money(valor: float | Decimal) -> str:
    d = Decimal(str(valor)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    texto = f"{d:,.2f}"
    return "R$ " + texto.replace(",", "X").replace(".", ",").replace("X", ".")


def _parse_data(data_str: str) -> datetime | None:
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(data_str.strip(), fmt)
        except ValueError:
            continue
    return None


def _gerar_numero(data_str: str) -> str:
    dt = _parse_data(data_str) or datetime.now()
    seq = dt.strftime("%H%M%S")
    return f"ACJ-{dt.strftime('%Y%m%d')}-{seq}"


def _calc_totais(itens: list[dict], desconto_tipo: str, desconto_valor: float) -> dict:
    subtotal = Decimal("0")
    linhas = []
    for i, item in enumerate(itens, start=1):
        qtd = Decimal(str(item["quantidade"]))
        preco = Decimal(str(item["preco_unitario"]))
        total = (qtd * preco).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        subtotal += total
        unidade = item.get("unidade") or guess_unidade(item.get("tipo_item", ""))
        linhas.append(
            {
                **item,
                "item_numero": i,
                "total": float(total),
                "unidade": unidade,
            }
        )

    desconto_valor_d = Decimal(str(desconto_valor or 0))
    if desconto_tipo == "porcentagem" and desconto_valor_d > 0:
        desconto_reais = (subtotal * desconto_valor_d / Decimal("100")).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        texto_desconto = f"{float(desconto_valor_d):g}%".replace(".", ",")
    elif desconto_tipo == "fixo" and desconto_valor_d > 0:
        desconto_reais = desconto_valor_d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        texto_desconto = _money(desconto_reais)
    else:
        desconto_reais = Decimal("0")
        texto_desconto = "—"

    total_geral = max(Decimal("0"), subtotal - desconto_reais)
    return {
        "linhas": linhas,
        "subtotal": float(subtotal),
        "desconto_reais": float(desconto_reais),
        "texto_desconto": texto_desconto,
        "total_geral": float(total_geral),
    }


def _styles() -> dict:
    styles = getSampleStyleSheet()
    font = "Roboto" if "Roboto" in pdfmetrics.getRegisteredFontNames() else "Helvetica"
    font_b = "Roboto-Bold" if "Roboto-Bold" in pdfmetrics.getRegisteredFontNames() else "Helvetica-Bold"
    laranja = _hex(CORES["laranja"])
    preto = _hex(CORES["preto"])
    cinza = _hex(CORES["cinza"])
    bronze = _hex(CORES["bronze"])

    custom = {
        "brand": ParagraphStyle(
            "brand", parent=styles["Normal"], fontName=font_b, fontSize=16,
            textColor=bronze, alignment=TA_LEFT, leading=20, spaceAfter=0,
        ),
        "brand_sub": ParagraphStyle(
            "brand_sub", parent=styles["Normal"], fontName=font_b, fontSize=9,
            textColor=laranja, alignment=TA_LEFT, leading=12, spaceAfter=0,
        ),
        "meta": ParagraphStyle(
            "meta", parent=styles["Normal"], fontName=font, fontSize=8,
            textColor=cinza, alignment=TA_LEFT, leading=11,
        ),
        "orcamento_title": ParagraphStyle(
            "orcamento_title", parent=styles["Normal"], fontName=font_b, fontSize=18,
            textColor=preto, alignment=TA_RIGHT, leading=22,
        ),
        "orcamento_meta": ParagraphStyle(
            "orcamento_meta", parent=styles["Normal"], fontName=font, fontSize=9,
            textColor=cinza, alignment=TA_RIGHT, leading=12,
        ),
        "section": ParagraphStyle(
            "section", parent=styles["Normal"], fontName=font_b, fontSize=8,
            textColor=laranja, alignment=TA_LEFT, leading=10, spaceAfter=2,
        ),
        "body": ParagraphStyle(
            "body", parent=styles["Normal"], fontName=font, fontSize=9,
            textColor=preto, alignment=TA_LEFT, leading=12,
        ),
        "body_b": ParagraphStyle(
            "body_b", parent=styles["Normal"], fontName=font_b, fontSize=9,
            textColor=preto, alignment=TA_LEFT, leading=12,
        ),
        "th": ParagraphStyle(
            "th", parent=styles["Normal"], fontName=font_b, fontSize=8,
            textColor=colors.white, alignment=TA_CENTER, leading=11,
        ),
        "td_c": ParagraphStyle(
            "td_c", parent=styles["Normal"], fontName=font, fontSize=8.5,
            textColor=preto, alignment=TA_CENTER, leading=11,
        ),
        "td_l": ParagraphStyle(
            "td_l", parent=styles["Normal"], fontName=font, fontSize=8.5,
            textColor=preto, alignment=TA_LEFT, leading=11,
        ),
        "td_lb": ParagraphStyle(
            "td_lb", parent=styles["Normal"], fontName=font_b, fontSize=8.5,
            textColor=preto, alignment=TA_LEFT, leading=11,
        ),
        "td_r": ParagraphStyle(
            "td_r", parent=styles["Normal"], fontName=font, fontSize=8.5,
            textColor=preto, alignment=TA_RIGHT, leading=11,
        ),
        "total_label": ParagraphStyle(
            "total_label", parent=styles["Normal"], fontName=font, fontSize=9,
            textColor=cinza, alignment=TA_RIGHT, leading=12,
        ),
        "total_value": ParagraphStyle(
            "total_value", parent=styles["Normal"], fontName=font_b, fontSize=9,
            textColor=preto, alignment=TA_RIGHT, leading=12,
        ),
        "total_final_label": ParagraphStyle(
            "total_final_label", parent=styles["Normal"], fontName=font_b, fontSize=11,
            textColor=colors.white, alignment=TA_LEFT, leading=14,
        ),
        "total_final_value": ParagraphStyle(
            "total_final_value", parent=styles["Normal"], fontName=font_b, fontSize=12,
            textColor=colors.white, alignment=TA_RIGHT, leading=14,
        ),
        "info": ParagraphStyle(
            "info", parent=styles["Normal"], fontName=font, fontSize=7.2,
            textColor=preto, alignment=TA_CENTER, leading=9.5,
        ),
        "info_b": ParagraphStyle(
            "info_b", parent=styles["Normal"], fontName=font_b, fontSize=7.2,
            textColor=preto, alignment=TA_CENTER, leading=9.5,
        ),
        "footer": ParagraphStyle(
            "footer", parent=styles["Normal"], fontName=font, fontSize=7.5,
            textColor=cinza, alignment=TA_CENTER, leading=10,
        ),
        "obs": ParagraphStyle(
            "obs", parent=styles["Normal"], fontName=font, fontSize=8,
            textColor=preto, alignment=TA_LEFT, leading=11,
        ),
    }
    return custom


def gerar_pdf_bytes(cliente: dict, gerais: dict, itens: list[dict]) -> bytes:
    _register_fonts()
    styles = _styles()

    totais = _calc_totais(
        itens,
        gerais.get("desconto_tipo", "porcentagem"),
        float(gerais.get("desconto_valor") or 0),
    )

    numero = gerais.get("numero_orcamento") or _gerar_numero(gerais.get("data", ""))
    data_ref = _parse_data(gerais.get("data", "")) or datetime.now()
    validade_dias = int(gerais.get("validade_dias") or EMPRESA["validade_dias"])
    validade = (data_ref + timedelta(days=validade_dias)).strftime("%d/%m/%Y")
    data_fmt = data_ref.strftime("%d/%m/%Y")

    buffer = io.BytesIO()
    page_w, page_h = A4
    margin = 14 * mm

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=12 * mm,
        bottomMargin=16 * mm,
    )
    content_w = page_w - 2 * margin
    elements: list = []

    laranja = _hex(CORES["laranja"])
    preto = _hex(CORES["preto"])
    concreto = _hex(CORES["concreto"])
    borda = _hex(CORES["borda"])
    carvao = _hex(CORES["carvao"])

    # --- Faixa superior de marca ---
    brand_bar = Table(
        [[Paragraph("ACJ LAJES TRELIÇADAS", styles["brand"])]],
        colWidths=[content_w],
    )
    brand_bar.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), carvao),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    brand_sub = Table(
        [[Paragraph("TRELIÇADAS · QUALIDADE EM LAJES", styles["brand_sub"])]],
        colWidths=[content_w],
    )
    brand_sub.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), carvao),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LINEBELOW", (0, 0), (-1, -1), 3, laranja),
            ]
        )
    )
    elements.append(brand_bar)
    elements.append(brand_sub)
    elements.append(Spacer(1, 6 * mm))

    # --- Cabeçalho: logo + orçamento ---
    # Redimensiona a logo antes (Vercel tem memória limitada; PNG original é pesado)
    logo_path = ASSETS_DIR / "logo.png"
    logo_el = Paragraph("<b>ACJ</b>", styles["body_b"])
    if logo_path.exists():
        try:
            from PIL import Image as PILImage

            buf = io.BytesIO()
            with PILImage.open(logo_path) as pil_logo:
                pil_logo = pil_logo.convert("RGBA")
                pil_logo.thumbnail((720, 420), PILImage.Resampling.LANCZOS)
                pil_logo.save(buf, format="PNG", optimize=True)
            buf.seek(0)
            logo = Image(buf)
            logo._restrictSize(48 * mm, 28 * mm)
            logo_el = logo
        except Exception:
            try:
                logo = Image(str(logo_path))
                logo._restrictSize(48 * mm, 28 * mm)
                logo_el = logo
            except Exception:
                logo_el = Paragraph("<b>ACJ</b>", styles["body_b"])

    right_block = [
        Paragraph("ORÇAMENTO", styles["orcamento_title"]),
        Spacer(1, 2 * mm),
        Paragraph(f"Nº <b>{numero}</b>", styles["orcamento_meta"]),
        Paragraph(f"Data: <b>{data_fmt}</b>", styles["orcamento_meta"]),
        Paragraph(f"Validade: <b>{validade}</b>", styles["orcamento_meta"]),
        Spacer(1, 1.5 * mm),
        Paragraph(f"CNPJ {EMPRESA['cnpj']}", styles["orcamento_meta"]),
    ]

    header = Table([[logo_el, right_block]], colWidths=[content_w * 0.48, content_w * 0.52])
    header.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (0, 0), "LEFT"),
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    elements.append(header)
    elements.append(Spacer(1, 4 * mm))

    # --- Contato ---
    wa_path = ASSETS_DIR / "whatsapp.png"
    if wa_path.exists():
        wa = Image(str(wa_path), width=4.2 * mm, height=4.2 * mm)
    else:
        wa = Paragraph("", styles["body"])

    contact_txt = Paragraph(
        f"Dúvidas? Fale com <b>{EMPRESA['contato']}</b> — {EMPRESA['telefone']}",
        styles["body"],
    )
    contact = Table([[contact_txt, wa]], colWidths=[content_w - 8 * mm, 8 * mm])
    contact.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), concreto),
                ("BOX", (0, 0), (-1, -1), 0.6, borda),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (0, 0), "LEFT"),
                ("ALIGN", (1, 0), (1, 0), "CENTER"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    elements.append(contact)
    elements.append(Spacer(1, 4 * mm))

    # --- Cliente ---
    doc_tipo = cliente.get("documento_tipo") or ""
    doc_num = cliente.get("documento_numero") or ""
    doc_fmt = formatar_documento(doc_tipo, doc_num) if doc_num else "—"
    nome = cliente.get("nome") or "—"
    endereco = cliente.get("endereco") or "—"

    cliente_rows = [
        [
            Paragraph("CLIENTE", styles["section"]),
            Paragraph("DOCUMENTO", styles["section"]),
        ],
        [
            Paragraph(f"<b>{nome}</b>", styles["body"]),
            Paragraph(f"<b>{doc_tipo or 'DOC'}:</b> {doc_fmt}", styles["body"]),
        ],
        [Paragraph("ENDEREÇO / OBRA", styles["section"]), ""],
        [Paragraph(endereco, styles["body"]), ""],
    ]
    cliente_table = Table(
        cliente_rows,
        colWidths=[content_w * 0.58, content_w * 0.42],
    )
    cliente_table.setStyle(
        TableStyle(
            [
                ("SPAN", (0, 2), (1, 2)),
                ("SPAN", (0, 3), (1, 3)),
                ("BACKGROUND", (0, 0), (-1, -1), colors.white),
                ("BOX", (0, 0), (-1, -1), 0.8, laranja),
                ("LINEBELOW", (0, 1), (-1, 1), 0.4, borda),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(cliente_table)
    elements.append(Spacer(1, 5 * mm))

    # --- Itens ---
    table_data = [[
        Paragraph("ITEM", styles["th"]),
        Paragraph("DESCRIÇÃO", styles["th"]),
        Paragraph("QTD", styles["th"]),
        Paragraph("UNIT.", styles["th"]),
        Paragraph("TOTAL", styles["th"]),
    ]]

    for linha in totais["linhas"]:
        tipo = str(linha.get("tipo_item", ""))
        extra = str(linha.get("descricao_adicional") or "").strip()
        if extra:
            desc = [
                Paragraph(extra, styles["td_l"]),
                Paragraph(tipo, styles["td_lb"]),
            ]
        else:
            desc = Paragraph(tipo, styles["td_lb"])

        un = linha.get("unidade") or "m²"
        qtd = float(linha["quantidade"])
        qtd_txt = f"{qtd:g}".replace(".", ",") + f" {un}"

        table_data.append([
            Paragraph(str(linha["item_numero"]), styles["td_c"]),
            desc,
            Paragraph(qtd_txt, styles["td_c"]),
            Paragraph(_money(linha["preco_unitario"]), styles["td_r"]),
            Paragraph(_money(linha["total"]), styles["td_r"]),
        ])

    col_w = [
        content_w * 0.08,
        content_w * 0.42,
        content_w * 0.15,
        content_w * 0.17,
        content_w * 0.18,
    ]
    items_table = Table(table_data, colWidths=col_w, repeatRows=1)
    items_style = [
        ("BACKGROUND", (0, 0), (-1, 0), carvao),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("ALIGN", (2, 0), (2, -1), "CENTER"),
        ("ALIGN", (3, 0), (-1, -1), "RIGHT"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, 0), 2.2, laranja),
        ("BOX", (0, 0), (-1, -1), 0.6, borda),
        ("LINEBELOW", (0, 1), (-1, -2), 0.3, borda),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, concreto]),
    ]
    items_table.setStyle(TableStyle(items_style))
    elements.append(items_table)
    elements.append(Spacer(1, 4 * mm))

    # --- Totais ---
    # Só mostra Subtotal/Desconto quando houver desconto aplicado (> 0)
    tem_desconto = float(totais.get("desconto_reais") or 0) > 0.0001
    if tem_desconto:
        totals_rows = [
            [
                Paragraph("Subtotal", styles["total_label"]),
                Paragraph(_money(totais["subtotal"]), styles["total_value"]),
            ],
            [
                Paragraph("Desconto", styles["total_label"]),
                Paragraph(totais["texto_desconto"], styles["total_value"]),
            ],
        ]
        totals_table = Table(totals_rows, colWidths=[content_w * 0.72, content_w * 0.28])
        totals_table.setStyle(
            TableStyle(
                [
                    ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(totals_table)
        elements.append(Spacer(1, 2 * mm))

    final_row = Table(
        [[
            Paragraph("TOTAL GERAL", styles["total_final_label"]),
            Paragraph(_money(totais["total_geral"]), styles["total_final_value"]),
        ]],
        colWidths=[content_w * 0.55, content_w * 0.45],
    )
    final_row.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), laranja),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ]
        )
    )
    elements.append(final_row)
    elements.append(Spacer(1, 5 * mm))

    # --- Condições ---
    prazo = gerais.get("prazo_entrega") or str(EMPRESA["prazo_padrao_dias"])
    forma = gerais.get("forma_pagamento") or EMPRESA["forma_pagamento_padrao"]
    dados_pag = gerais.get("dados_pagamento") or EMPRESA["pix_texto"]
    dados_pag_html = dados_pag.replace("\n", "<br/>")

    info_data = [
        [Paragraph(
            f"<b>ENTREGA</b><br/>Efetuada em até <b>{prazo} dias</b> após o pagamento.",
            styles["info"],
        )],
        [Paragraph(f"<b>FORMA DE PAGAMENTO</b><br/>{forma}", styles["info"])],
        [Paragraph(f"<b>DADOS PARA PAGAMENTO</b><br/>{dados_pag_html}", styles["info"])],
    ]
    info_table = Table(info_data, colWidths=[content_w])
    info_table.setStyle(
        TableStyle(
            [
                ("BOX", (0, 0), (-1, -1), 0.7, borda),
                ("LINEBELOW", (0, 0), (-1, 0), 0.4, borda),
                ("LINEBELOW", (0, 1), (-1, 1), 0.4, borda),
                ("BACKGROUND", (0, 0), (-1, 0), concreto),
                ("BACKGROUND", (0, 1), (-1, 1), colors.white),
                ("BACKGROUND", (0, 2), (-1, 2), concreto),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    elements.append(info_table)

    obs = (gerais.get("observacoes") or "").strip()
    if obs:
        elements.append(Spacer(1, 4 * mm))
        obs_block = Table(
            [[
                Paragraph("OBSERVAÇÕES", styles["section"]),
            ], [
                Paragraph(obs.replace("\n", "<br/>"), styles["obs"]),
            ]],
            colWidths=[content_w],
        )
        obs_block.setStyle(
            TableStyle(
                [
                    ("BOX", (0, 0), (-1, -1), 0.6, borda),
                    ("BACKGROUND", (0, 0), (-1, 0), concreto),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        elements.append(KeepTogether(obs_block))

    elements.append(Spacer(1, 6 * mm))
    elements.append(
        Paragraph(
            "Orçamento sujeito a alteração após a validade informada. "
            "Obrigado pela preferência — ACJ Lajes Treliçadas.",
            styles["footer"],
        )
    )

    def _footer(canvas, _doc):
        canvas.saveState()
        canvas.setStrokeColor(laranja)
        canvas.setLineWidth(2)
        canvas.line(margin, 10 * mm, page_w - margin, 10 * mm)
        canvas.setFillColor(_hex(CORES["cinza"]))
        canvas.setFont("Helvetica", 7.5)
        canvas.drawString(margin, 6 * mm, EMPRESA["nome"])
        canvas.drawRightString(page_w - margin, 6 * mm, f"Página {_doc.page}")
        canvas.restoreState()

    doc.build(elements, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()


def nome_arquivo_sugerido(cliente_nome: str, data_str: str) -> str:
    """Usa o nome do cliente exatamente como informado (só remove caracteres inválidos de arquivo)."""
    nome = (cliente_nome or "Cliente").strip()
    for ch in '\\/:*?"<>|\n\r\t':
        nome = nome.replace(ch, "")
    nome = " ".join(nome.split()) or "Cliente"
    dt = _parse_data(data_str) or datetime.now()
    return f"Orçamento_ACJ_{nome}_{dt.strftime('%Y%m%d')}.pdf"
