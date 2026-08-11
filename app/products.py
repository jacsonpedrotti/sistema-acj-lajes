from __future__ import annotations

import json
import os
import tempfile
import threading
from pathlib import Path
from typing import Any

from app.config import DATA_DIR, PRODUTOS_PADRAO, UNIDADES_POR_PALAVRA

_LOCK = threading.Lock()
_BUNDLE_FILE = DATA_DIR / "products.json"
_TMP_FILE = Path(tempfile.gettempdir()) / "acj_products.json"
_memory_extras: list[dict[str, Any]] = []


def _safe_read(path: Path) -> list[dict[str, Any]] | None:
    try:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
    except (OSError, json.JSONDecodeError, TypeError):
        return None
    return None


def _safe_write(path: Path, data: list[dict[str, Any]]) -> bool:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return True
    except OSError:
        # Vercel / serverless: filesystem read-only (exceto /tmp)
        return False


def _merge_catalog(raw: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    by_name: dict[str, dict[str, Any]] = {}
    for p in PRODUTOS_PADRAO:
        by_name[p["nome"].upper()] = dict(p)
    for p in raw or []:
        nome = str(p.get("nome", "")).strip().upper()
        if not nome:
            continue
        by_name[nome] = {
            "nome": nome,
            "unidade": (p.get("unidade") or guess_unidade_fast(nome) or "m²"),
        }
    for p in _memory_extras:
        nome = str(p.get("nome", "")).strip().upper()
        if nome:
            by_name[nome] = {
                "nome": nome,
                "unidade": p.get("unidade") or "m²",
            }

    ordem = {p["nome"].upper(): i for i, p in enumerate(PRODUTOS_PADRAO)}
    items = list(by_name.values())
    items.sort(key=lambda p: (ordem.get(p["nome"].upper(), 10_000), p["nome"]))
    return items


def guess_unidade_fast(nome: str) -> str:
    nome_u = (nome or "").strip().upper()
    for produto in PRODUTOS_PADRAO:
        if produto["nome"].upper() == nome_u:
            return produto.get("unidade", "m²")
    for chave, unidade in UNIDADES_POR_PALAVRA.items():
        if chave in nome_u:
            return unidade
    return "m²"


def list_products() -> list[dict[str, Any]]:
    with _LOCK:
        # 1) extras temporários do ambiente (Vercel /tmp)
        tmp_data = _safe_read(_TMP_FILE)
        # 2) catálogo empacotado no deploy (somente leitura)
        bundle_data = _safe_read(_BUNDLE_FILE)
        return _merge_catalog((tmp_data or []) + (bundle_data or []))


def guess_unidade(nome: str) -> str:
    nome_u = (nome or "").strip().upper()
    for produto in list_products():
        if produto.get("nome", "").upper() == nome_u:
            return produto.get("unidade", "m²")
    return guess_unidade_fast(nome_u)


def add_or_update_product(nome: str, unidade: str | None = None) -> dict[str, Any]:
    """Atualiza catálogo sem quebrar em filesystem read-only (Vercel)."""
    nome = nome.strip().upper()
    if not nome:
        raise ValueError("Nome do produto é obrigatório")
    unidade = (unidade or guess_unidade(nome)).strip() or "m²"
    novo = {"nome": nome, "unidade": unidade}

    with _LOCK:
        # memória da instância
        for i, item in enumerate(_memory_extras):
            if item.get("nome", "").upper() == nome:
                _memory_extras[i] = novo
                break
        else:
            _memory_extras.append(novo)

        # tenta persistir em /tmp (único gravável na Vercel)
        current = _safe_read(_TMP_FILE) or _safe_read(_BUNDLE_FILE) or list(PRODUTOS_PADRAO)
        updated = False
        for item in current:
            if str(item.get("nome", "")).upper() == nome:
                item["nome"] = nome
                item["unidade"] = unidade
                updated = True
                break
        if not updated:
            current.append(novo)
        _safe_write(_TMP_FILE, current)

        # tenta data/ local (dev); ignora se read-only
        if os.environ.get("VERCEL") != "1":
            _safe_write(_BUNDLE_FILE, current)

    return novo
