from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


class ItemOrcamento(BaseModel):
    tipo_item: str = Field(..., min_length=1)
    descricao_adicional: str = ""
    quantidade: float = Field(..., gt=0)
    preco_unitario: float = Field(..., ge=0)
    unidade: Optional[str] = None

    @field_validator("tipo_item")
    @classmethod
    def strip_tipo(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Tipo do item é obrigatório")
        return v.upper()

    @field_validator("descricao_adicional")
    @classmethod
    def strip_desc(cls, v: str) -> str:
        return (v or "").strip()


class DadosCliente(BaseModel):
    nome: str = ""
    endereco: str = ""
    documento_tipo: Literal["CPF", "CNPJ", ""] = "CPF"
    documento_numero: str = ""

    @field_validator("nome", "endereco", "documento_numero")
    @classmethod
    def strip_text(cls, v: str) -> str:
        return (v or "").strip()


class DadosGerais(BaseModel):
    data: str
    prazo_entrega: str = "7"
    forma_pagamento: str = "PIX OU DINHEIRO"
    dados_pagamento: str = ""
    observacoes: str = ""
    validade_dias: int = 15
    numero_orcamento: Optional[str] = None
    desconto_tipo: Literal["porcentagem", "fixo"] = "porcentagem"
    desconto_valor: float = Field(0, ge=0)


class OrcamentoRequest(BaseModel):
    cliente: DadosCliente
    gerais: DadosGerais
    itens: list[ItemOrcamento] = Field(..., min_length=1)


class ProdutoCreate(BaseModel):
    nome: str = Field(..., min_length=1)
    unidade: str = "m²"

    @field_validator("nome")
    @classmethod
    def normalize_nome(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("unidade")
    @classmethod
    def normalize_unidade(cls, v: str) -> str:
        v = (v or "m²").strip()
        return v or "m²"
