from __future__ import annotations

import httpx

from app.config import EMPRESA


def apenas_digitos(valor: str) -> str:
    return "".join(ch for ch in (valor or "") if ch.isdigit())


def formatar_cnpj(numero: str) -> str:
    n = apenas_digitos(numero)
    if len(n) != 14:
        return numero
    return f"{n[:2]}.{n[2:5]}.{n[5:8]}/{n[8:12]}-{n[12:]}"


def formatar_cpf(numero: str) -> str:
    n = apenas_digitos(numero)
    if len(n) != 11:
        return numero
    return f"{n[:3]}.{n[3:6]}.{n[6:9]}-{n[9:]}"


def formatar_documento(tipo: str, numero: str) -> str:
    if tipo == "CNPJ":
        return formatar_cnpj(numero)
    if tipo == "CPF":
        return formatar_cpf(numero)
    return numero


def _montar_endereco(dados: dict) -> str:
    partes = []
    logradouro = (dados.get("logradouro") or "").strip()
    numero = (dados.get("numero") or "").strip()
    complemento = (dados.get("complemento") or "").strip()
    bairro = (dados.get("bairro") or "").strip()
    municipio = (dados.get("municipio") or "").strip()
    uf = (dados.get("uf") or "").strip()
    cep = apenas_digitos(dados.get("cep") or "")

    rua = logradouro
    if numero:
        rua = f"{rua}, {numero}" if rua else numero
    if complemento:
        rua = f"{rua} - {complemento}" if rua else complemento
    if rua:
        partes.append(rua)
    if bairro:
        partes.append(bairro)
    cidade_uf = " - ".join(p for p in [municipio, uf] if p)
    if cidade_uf:
        partes.append(cidade_uf)
    if len(cep) == 8:
        partes.append(f"CEP {cep[:5]}-{cep[5:]}")
    return " — ".join(partes)


async def consultar_cnpj(cnpj: str) -> dict:
    """Consulta CNPJ na BrasilAPI. Não consulta o próprio CNPJ da ACJ como cliente."""
    limpo = apenas_digitos(cnpj)
    if len(limpo) != 14:
        return {"ok": False, "erro": "CNPJ deve ter 14 dígitos."}

    if limpo == EMPRESA["cnpj_limpo"]:
        return {
            "ok": True,
            "cnpj": formatar_cnpj(limpo),
            "nome": EMPRESA["nome"],
            "razao_social": EMPRESA["razao_social"],
            "endereco": "",
            "aviso": "Este é o CNPJ da própria ACJ. Preencha o cliente manualmente.",
        }

    url = f"https://brasilapi.com.br/api/cnpj/v1/{limpo}"
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            resp = await client.get(url)
    except httpx.TimeoutException:
        return {"ok": False, "erro": "Tempo esgotado ao consultar o CNPJ. Tente novamente."}
    except httpx.RequestError:
        return {"ok": False, "erro": "Não foi possível conectar à consulta de CNPJ."}

    if resp.status_code == 404:
        return {"ok": False, "erro": "CNPJ não encontrado."}
    if resp.status_code != 200:
        return {"ok": False, "erro": f"Falha na consulta (código {resp.status_code})."}

    dados = resp.json()
    nome = (
        (dados.get("nome_fantasia") or "").strip()
        or (dados.get("razao_social") or "").strip()
        or (dados.get("nome") or "").strip()
    )
    razao = (dados.get("razao_social") or dados.get("nome") or "").strip()
    endereco = _montar_endereco(dados)

    return {
        "ok": True,
        "cnpj": formatar_cnpj(limpo),
        "nome": nome,
        "razao_social": razao,
        "endereco": endereco,
        "situacao": dados.get("descricao_situacao_cadastral") or "",
        "raw": {
            "municipio": dados.get("municipio"),
            "uf": dados.get("uf"),
            "telefone": dados.get("ddd_telefone_1"),
        },
    }
