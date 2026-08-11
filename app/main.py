from __future__ import annotations

from datetime import date
from urllib.parse import quote

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.cnpj_service import consultar_cnpj
from app.config import EMPRESA, STATIC_DIR, TEMPLATES_DIR
from app.models import OrcamentoRequest, ProdutoCreate
from app.pdf_service import gerar_pdf_bytes, nome_arquivo_sugerido
from app.products import add_or_update_product, guess_unidade, list_products

app = FastAPI(
    title="ACJ Lajes — Gerador de Orçamentos",
    description="Sistema web de orçamentos da ACJ Lajes Treliçadas",
    version="2.0.0",
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "empresa": EMPRESA,
            "hoje": date.today().strftime("%Y-%m-%d"),
        },
    )


@app.get("/api/produtos")
async def api_produtos():
    return {"produtos": list_products()}


@app.post("/api/produtos")
async def api_criar_produto(payload: ProdutoCreate):
    produto = add_or_update_product(payload.nome, payload.unidade)
    return {"ok": True, "produto": produto}


@app.get("/api/produtos/unidade")
async def api_unidade(nome: str):
    return {"nome": nome, "unidade": guess_unidade(nome)}


@app.get("/api/cnpj/{cnpj}")
async def api_cnpj(cnpj: str):
    resultado = await consultar_cnpj(cnpj)
    if not resultado.get("ok"):
        raise HTTPException(status_code=404, detail=resultado.get("erro", "CNPJ não encontrado"))
    return resultado


@app.post("/api/orcamento/pdf")
async def api_orcamento_pdf(payload: OrcamentoRequest):
    # Persistir produtos novos — nunca pode derrubar a geração do PDF
    # (na Vercel o filesystem é read-only; a gravação é best-effort)
    for item in payload.itens:
        try:
            add_or_update_product(
                item.tipo_item, item.unidade or guess_unidade(item.tipo_item)
            )
        except Exception:  # noqa: BLE001
            pass

    cliente = payload.cliente.model_dump()
    gerais = payload.gerais.model_dump()
    if not gerais.get("dados_pagamento"):
        gerais["dados_pagamento"] = EMPRESA["pix_texto"]

    itens = []
    for item in payload.itens:
        d = item.model_dump()
        if not d.get("unidade"):
            d["unidade"] = guess_unidade(d["tipo_item"])
        itens.append(d)

    try:
        pdf_bytes = gerar_pdf_bytes(cliente, gerais, itens)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Erro ao gerar PDF: {exc}") from exc

    filename = nome_arquivo_sugerido(cliente.get("nome", ""), gerais.get("data", ""))
    # Fallback ASCII com transliteração (Ç→C), sem apagar letras
    ascii_fallback = _ascii_filename(filename)
    encoded = quote(filename, safe="")

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f"attachment; filename=\"{ascii_fallback}\"; "
                f"filename*=UTF-8''{encoded}"
            ),
            "Content-Length": str(len(pdf_bytes)),
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "X-Filename": encoded,
            "Access-Control-Expose-Headers": "Content-Disposition, X-Filename",
        },
    )


def _ascii_filename(name: str) -> str:
    """Converte acentos sem remover letras (Treliçadas → Trelicadas)."""
    tabela = str.maketrans(
        {
            "á": "a", "à": "a", "â": "a", "ã": "a", "ä": "a",
            "Á": "A", "À": "A", "Â": "A", "Ã": "A", "Ä": "A",
            "é": "e", "è": "e", "ê": "e", "ë": "e",
            "É": "E", "È": "E", "Ê": "E", "Ë": "E",
            "í": "i", "ì": "i", "î": "i", "ï": "i",
            "Í": "I", "Ì": "I", "Î": "I", "Ï": "I",
            "ó": "o", "ò": "o", "ô": "o", "õ": "o", "ö": "o",
            "Ó": "O", "Ò": "O", "Ô": "O", "Õ": "O", "Ö": "O",
            "ú": "u", "ù": "u", "û": "u", "ü": "u",
            "Ú": "U", "Ù": "U", "Û": "U", "Ü": "U",
            "ç": "c", "Ç": "C",
            "ñ": "n", "Ñ": "N",
        }
    )
    texto = (name or "Orcamento_ACJ.pdf").translate(tabela)
    texto = "".join(ch if ord(ch) < 128 else "" for ch in texto)
    texto = texto.replace('"', "").strip() or "Orcamento_ACJ.pdf"
    if not texto.lower().endswith(".pdf"):
        texto += ".pdf"
    return texto


@app.get("/api/empresa")
async def api_empresa():
    return EMPRESA
