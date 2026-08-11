# ACJ Lajes Treliçadas — Gerador de Orçamentos (Web)

Sistema online para criar orçamentos profissionais da **ACJ Lajes Treliçadas**, acessível pelo celular, tablet ou computador.

## Funcionalidades

- Interface responsiva com a identidade visual da ACJ (logo, laranja e bronze)
- Catálogo de produtos com sugestões + **digitação livre** de produtos novos
- Consulta automática de **CNPJ** (nome e endereço via BrasilAPI)
- PDF redesenhado: número do orçamento, validade, branding e totais em destaque
- Desconto em % ou valor fixo, observações e condições de pagamento
- Produtos novos ficam salvos para a próxima vez

O aplicativo desktop (`orcamento_app.py` / EXE) continua disponível na pasta.

## Como rodar

### 1. Instalar dependências

```bash
python -m pip install -r requirements.txt
```

### 2. Iniciar o servidor

```bash
python run.py
```

### 3. Abrir no navegador

- Neste computador: [http://127.0.0.1:8000](http://127.0.0.1:8000)
- No celular/tablet (mesma rede Wi‑Fi): `http://SEU_IP_DA_REDE:8000`

Para descobrir o IP no Windows:

```bash
ipconfig
```

Procure o endereço IPv4 da placa Wi‑Fi/Ethernet.

## Uso rápido

1. Informe o **CNPJ** do cliente e clique em **Buscar** (ou saia do campo)
2. Confira nome e endereço (podem ser editados)
3. Adicione itens — escolha da lista ou digite um produto novo
4. Ajuste prazo, pagamento e desconto
5. Clique em **Gerar PDF do orçamento**

## Estrutura

```
app/           → API + geração de PDF + consulta CNPJ
templates/     → Página principal
static/        → CSS, JS, logo e fontes
data/          → Catálogo de produtos (JSON)
orcamento_app.py → Versão desktop original (Tkinter)
```

## Observações

- A consulta de CNPJ depende da internet (API pública BrasilAPI)
- O EXE antigo continua útil offline; o sistema web é o caminho para uso no celular
