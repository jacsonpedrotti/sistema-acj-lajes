from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"
DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = STATIC_DIR / "img"

EMPRESA = {
    "nome": "ACJ LAJES TRELIÇADAS",
    "razao_social": "AIRTON PEDROTTI ME",
    "cnpj": "00.970.886/0001-04",
    "cnpj_limpo": "00970886000104",
    "contato": "AIRTON",
    "telefone": "(48) 9 8427-2395",
    "telefone_limpo": "5548984272395",
    "pix": "00.970.886/0001-04",
    "pix_texto": (
        "CHAVE PIX CNPJ - 00.970.886/0001-04 — "
        "ACJ LAJES TRELIÇADAS OU AIRTON PEDROTTI ME"
    ),
    "forma_pagamento_padrao": "PIX OU DINHEIRO",
    "prazo_padrao_dias": 7,
    "validade_dias": 7,
}

# Identidade visual da logo: preto, laranja das treliças, bronze do "ACJ LAJES"
CORES = {
    "preto": "#111111",
    "carvao": "#1C1C1C",
    "laranja": "#E85D04",
    "laranja_escuro": "#C44A00",
    "bronze": "#B8956A",
    "concreto": "#F4F1EC",
    "cinza": "#6B6B6B",
    "borda": "#E0DBD3",
    "branco": "#FFFFFF",
    "vermelho_total": "#C1121F",
}

PRODUTOS_PADRAO = [
    {"nome": "LAJE TRELIÇADA H8 COM CERÂMICA", "unidade": "m²"},
    {"nome": "LAJE TRELIÇADA H8 COM EPS", "unidade": "m²"},
    {"nome": "LAJE TRELIÇADA H12 COM CERÂMICA", "unidade": "m²"},
    {"nome": "LAJE TRELIÇADA H12 COM EPS", "unidade": "m²"},
    {"nome": "LAJE TRELIÇADA H16 COM CERÂMICA", "unidade": "m²"},
    {"nome": "LAJE TRELIÇADA H16 COM EPS", "unidade": "m²"},
    {"nome": "LAJE TRELIÇADA H30 COM CERÂMICA", "unidade": "m²"},
    {"nome": "LAJE TRELIÇADA H30 COM EPS", "unidade": "m²"},
    {"nome": "PONTO DE LUZ CONCRETO", "unidade": "un"},
    {"nome": "MALHA POP", "unidade": "un"},
    {"nome": "PEÇA EPS", "unidade": "un"},
]

UNIDADES_POR_PALAVRA = {
    "MALHA POP": "un",
    "PEÇA EPS": "un",
    "PECA EPS": "un",
    "PONTO DE LUZ": "un",
}
