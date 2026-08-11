from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from app.config import DATA_DIR, PRODUTOS_PADRAO, UNIDADES_POR_PALAVRA

_LOCK = threading.Lock()
_PRODUCTS_FILE = DATA_DIR / "products.json"


def _ensure_file() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not _PRODUCTS_FILE.exists():
        _PRODUCTS_FILE.write_text(
            json.dumps(PRODUTOS_PADRAO, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


def list_products() -> list[dict[str, Any]]:
    _ensure_file()
    with _LOCK:
        data = json.loads(_PRODUCTS_FILE.read_text(encoding="utf-8"))
        # garante que todos os produtos padrão existam no arquivo
        existentes = {str(p.get("nome", "")).upper() for p in data}
        faltando = [p for p in PRODUTOS_PADRAO if p["nome"].upper() not in existentes]
        if faltando:
            data.extend(faltando)
            _PRODUCTS_FILE.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

    nomes_padrao = {p["nome"] for p in PRODUTOS_PADRAO}
    padrao = [p for p in data if p.get("nome") in nomes_padrao]
    extras = sorted(
        [p for p in data if p.get("nome") not in nomes_padrao],
        key=lambda p: p.get("nome", ""),
    )
    ordem = {p["nome"]: i for i, p in enumerate(PRODUTOS_PADRAO)}
    padrao.sort(key=lambda p: ordem.get(p["nome"], 999))
    return padrao + extras


def guess_unidade(nome: str) -> str:
    nome_u = (nome or "").strip().upper()
    for produto in list_products():
        if produto.get("nome", "").upper() == nome_u:
            return produto.get("unidade", "m²")
    for chave, unidade in UNIDADES_POR_PALAVRA.items():
        if chave in nome_u:
            return unidade
    return "m²"


def add_or_update_product(nome: str, unidade: str | None = None) -> dict[str, Any]:
    nome = nome.strip().upper()
    if not nome:
        raise ValueError("Nome do produto é obrigatório")
    unidade = (unidade or guess_unidade(nome)).strip() or "m²"

    _ensure_file()
    with _LOCK:
        data = json.loads(_PRODUCTS_FILE.read_text(encoding="utf-8"))
        for item in data:
            if item.get("nome", "").upper() == nome:
                item["unidade"] = unidade
                _PRODUCTS_FILE.write_text(
                    json.dumps(data, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                return item
        novo = {"nome": nome, "unidade": unidade}
        data.append(novo)
        _PRODUCTS_FILE.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return novo
