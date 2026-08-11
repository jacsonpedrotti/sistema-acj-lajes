(() => {
  "use strict";

  const state = {
    itens: [],
    produtos: [],
  };

  const els = {
    form: document.getElementById("orcamentoForm"),
    documentoTipo: document.getElementById("documentoTipo"),
    documentoNumero: document.getElementById("documentoNumero"),
    btnBuscarCnpj: document.getElementById("btnBuscarCnpj"),
    cnpjStatus: document.getElementById("cnpjStatus"),
    clienteNome: document.getElementById("clienteNome"),
    clienteEndereco: document.getElementById("clienteEndereco"),
    dataOrcamento: document.getElementById("dataOrcamento"),
    prazoEntrega: document.getElementById("prazoEntrega"),
    validadeDias: document.getElementById("validadeDias"),
    formaPagamento: document.getElementById("formaPagamento"),
    dadosPagamento: document.getElementById("dadosPagamento"),
    descontoTipo: document.getElementById("descontoTipo"),
    descontoValor: document.getElementById("descontoValor"),
    observacoes: document.getElementById("observacoes"),
    tipoItem: document.getElementById("tipoItem"),
    unidadeItem: document.getElementById("unidadeItem"),
    descricaoAdicional: document.getElementById("descricaoAdicional"),
    quantidade: document.getElementById("quantidade"),
    precoUnitario: document.getElementById("precoUnitario"),
    listaProdutos: document.getElementById("listaProdutos"),
    btnToggleProdutos: document.getElementById("btnToggleProdutos"),
    btnAddItem: document.getElementById("btnAddItem"),
    itensBody: document.getElementById("itensBody"),
    itensCards: document.getElementById("itensCards"),
    subtotalDisplay: document.getElementById("subtotalDisplay"),
    descontoDisplay: document.getElementById("descontoDisplay"),
    subtotalBlock: document.getElementById("subtotalBlock"),
    descontoBlock: document.getElementById("descontoBlock"),
    totalGeralDisplay: document.getElementById("totalGeralDisplay"),
    totalGeralBar: document.getElementById("totalGeralBar"),
    totalSticky: document.getElementById("totalSticky"),
    actionsBar: document.getElementById("actionsBar"),
    btnGerarPdf: document.getElementById("btnGerarPdf"),
    btnLimpar: document.getElementById("btnLimpar"),
    toast: document.getElementById("toast"),
  };

  function syncActionsHeight() {
    if (!els.actionsBar) return;
    const h = els.actionsBar.offsetHeight || 0;
    document.documentElement.style.setProperty("--actions-h", `${h}px`);
  }

  function toast(msg, isError = false) {
    els.toast.textContent = msg;
    els.toast.classList.toggle("error", !!isError);
    els.toast.classList.add("show");
    clearTimeout(toast._t);
    toast._t = setTimeout(() => els.toast.classList.remove("show"), 3200);
  }

  function onlyDigits(v) {
    return String(v || "").replace(/\D/g, "");
  }

  function parseNumber(v) {
    if (v == null || v === "") return NaN;
    const raw = String(v).trim();
    // aceita 1.234,56 e 1234,56 / 1234.56
    const normalized = raw.includes(",")
      ? raw.replace(/\./g, "").replace(",", ".")
      : raw.replace(",", ".");
    const n = Number(normalized);
    return Number.isFinite(n) ? n : NaN;
  }

  function money(n) {
    return (n || 0).toLocaleString("pt-BR", {
      style: "currency",
      currency: "BRL",
    });
  }

  function formatDocMask(tipo, raw) {
    const d = onlyDigits(raw);
    if (tipo === "CPF") {
      return d
        .slice(0, 11)
        .replace(/(\d{3})(\d)/, "$1.$2")
        .replace(/(\d{3})(\d)/, "$1.$2")
        .replace(/(\d{3})(\d{1,2})$/, "$1-$2");
    }
    return d
      .slice(0, 14)
      .replace(/^(\d{2})(\d)/, "$1.$2")
      .replace(/^(\d{2})\.(\d{3})(\d)/, "$1.$2.$3")
      .replace(/\.(\d{3})(\d)/, ".$1/$2")
      .replace(/(\d{4})(\d)/, "$1-$2");
  }

  function calcTotais() {
    const subtotal = state.itens.reduce(
      (acc, item) => acc + item.quantidade * item.preco_unitario,
      0
    );
    const raw = String(els.descontoValor.value || "").trim();
    let desconto = raw === "" ? 0 : parseNumber(raw);
    if (!Number.isFinite(desconto) || desconto < 0) desconto = 0;

    let descontoReais = 0;
    let descontoTexto = "";
    if (desconto > 0 && els.descontoTipo.value === "porcentagem") {
      if (desconto > 100) desconto = 100;
      descontoReais = (subtotal * desconto) / 100;
      descontoTexto = `${String(desconto).replace(".", ",")}%`;
    } else if (desconto > 0) {
      descontoReais = desconto;
      descontoTexto = money(descontoReais);
    }

    const total = Math.max(0, subtotal - descontoReais);
    return {
      subtotal,
      descontoReais,
      descontoTexto,
      total,
      temDesconto: descontoReais > 0,
    };
  }

  function renderTotais() {
    const t = calcTotais();
    const totalTxt = money(t.total);
    els.subtotalDisplay.textContent = money(t.subtotal);
    els.descontoDisplay.textContent = t.descontoTexto || "—";
    els.totalGeralDisplay.textContent = totalTxt;
    els.totalGeralBar.textContent = totalTxt;
    if (els.totalSticky) els.totalSticky.textContent = totalTxt;
    if (els.subtotalBlock) els.subtotalBlock.hidden = !t.temDesconto;
    if (els.descontoBlock) els.descontoBlock.hidden = !t.temDesconto;
    requestAnimationFrame(syncActionsHeight);
  }

  function renderItens() {
    if (!state.itens.length) {
      els.itensBody.innerHTML =
        '<tr class="empty-row"><td colspan="6">Nenhum item ainda. Adicione o primeiro produto acima.</td></tr>';
      if (els.itensCards) {
        els.itensCards.innerHTML =
          '<div class="items-empty">Nenhum item ainda.<br/>Adicione o primeiro produto acima.</div>';
      }
      renderTotais();
      return;
    }

    els.itensBody.innerHTML = state.itens
      .map((item, idx) => {
        const total = item.quantidade * item.preco_unitario;
        const extra = item.descricao_adicional
          ? `<span class="item-sub">${escapeHtml(item.descricao_adicional)}</span>`
          : "";
        const qtd = `${String(item.quantidade).replace(".", ",")} ${item.unidade}`;
        return `
          <tr>
            <td>${idx + 1}</td>
            <td>
              <span class="item-title">${escapeHtml(item.tipo_item)}</span>
              ${extra}
            </td>
            <td>${escapeHtml(qtd)}</td>
            <td>${money(item.preco_unitario)}</td>
            <td>${money(total)}</td>
            <td><button type="button" class="btn-icon" data-remove="${idx}" title="Remover" aria-label="Remover item">×</button></td>
          </tr>`;
      })
      .join("");

    if (els.itensCards) {
      els.itensCards.innerHTML = state.itens
        .map((item, idx) => {
          const total = item.quantidade * item.preco_unitario;
          const extra = item.descricao_adicional
            ? `<span class="item-sub">${escapeHtml(item.descricao_adicional)}</span>`
            : "";
          const qtd = `${String(item.quantidade).replace(".", ",")} ${item.unidade}`;
          return `
            <article class="item-card">
              <div class="item-card-top">
                <div>
                  <span class="item-card-idx">${idx + 1}</span>
                  <span class="item-card-title">${escapeHtml(item.tipo_item)}</span>
                  ${extra}
                </div>
                <button type="button" class="btn-icon" data-remove="${idx}" title="Remover" aria-label="Remover item">×</button>
              </div>
              <div class="item-card-meta">
                <div><span>Qtd</span><strong>${escapeHtml(qtd)}</strong></div>
                <div><span>Unitário</span><strong>${money(item.preco_unitario)}</strong></div>
                <div class="full"><span>Total do item</span><strong>${money(total)}</strong></div>
              </div>
            </article>`;
        })
        .join("");
    }

    renderTotais();
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function closeProdutosList() {
    els.listaProdutos.hidden = true;
    els.tipoItem.setAttribute("aria-expanded", "false");
  }

  function renderProdutosList(filterText = "", { showAll = false } = {}) {
    const q = showAll ? "" : String(filterText || "").trim().toUpperCase();
    const filtered = state.produtos.filter((p) => {
      if (!q) return true;
      return String(p.nome || "").toUpperCase().includes(q);
    });

    if (!filtered.length) {
      els.listaProdutos.innerHTML =
        '<li class="empty">Nenhum produto encontrado — continue digitando para criar um novo</li>';
    } else {
      els.listaProdutos.innerHTML = filtered
        .map(
          (p, i) =>
            `<li role="option" data-nome="${escapeHtml(p.nome)}" data-unidade="${escapeHtml(
              p.unidade || "m²"
            )}" class="${i === 0 ? "active" : ""}">${escapeHtml(p.nome)}</li>`
        )
        .join("");
    }

    els.listaProdutos.hidden = false;
    els.tipoItem.setAttribute("aria-expanded", "true");
  }

  function openProdutosList(showAll = false) {
    renderProdutosList(els.tipoItem.value, { showAll });
  }

  function selectProduto(nome, unidade) {
    els.tipoItem.value = nome;
    if (unidade) els.unidadeItem.value = unidade;
    closeProdutosList();
    els.quantidade.focus();
  }

  async function loadProdutos() {
    try {
      const res = await fetch("/api/produtos");
      const data = await res.json();
      state.produtos = data.produtos || [];
      // não pré-preenche: assim o clique mostra a lista completa
      if (!els.tipoItem.value) {
        els.tipoItem.placeholder = "Digite ou clique ▾ para ver todas as opções";
      }
    } catch {
      toast("Não foi possível carregar a lista de produtos.", true);
    }
  }

  async function syncUnidadeFromProduto() {
    const nome = els.tipoItem.value.trim();
    if (!nome) return;
    const local = state.produtos.find(
      (p) => p.nome.toUpperCase() === nome.toUpperCase()
    );
    if (local?.unidade) {
      els.unidadeItem.value = local.unidade;
      return;
    }
    try {
      const res = await fetch(`/api/produtos/unidade?nome=${encodeURIComponent(nome)}`);
      if (!res.ok) return;
      const data = await res.json();
      if (data.unidade) els.unidadeItem.value = data.unidade;
    } catch {
      /* ignore */
    }
  }

  function addItem() {
    const tipo = els.tipoItem.value.trim();
    const qtd = parseNumber(els.quantidade.value);
    const preco = parseNumber(els.precoUnitario.value);
    const unidade = els.unidadeItem.value || "m²";
    const desc = els.descricaoAdicional.value.trim();

    if (!tipo) {
      toast("Informe o produto / tipagem.", true);
      els.tipoItem.focus();
      return;
    }
    if (!Number.isFinite(qtd) || qtd <= 0) {
      toast("Quantidade inválida.", true);
      els.quantidade.focus();
      return;
    }
    if (!Number.isFinite(preco) || preco < 0) {
      toast("Preço unitário inválido.", true);
      els.precoUnitario.focus();
      return;
    }

    state.itens.push({
      tipo_item: tipo.toUpperCase(),
      descricao_adicional: desc,
      quantidade: qtd,
      preco_unitario: preco,
      unidade,
    });

    // Se for produto novo, já inclui na lista local
    if (!state.produtos.some((p) => p.nome === tipo.toUpperCase())) {
      state.produtos.push({ nome: tipo.toUpperCase(), unidade });
    }

    els.descricaoAdicional.value = "";
    els.quantidade.value = "";
    els.precoUnitario.value = "";
    // No celular, evita abrir teclado de novo; no desktop foca quantidade
    if (window.matchMedia("(min-width: 960px)").matches) {
      els.quantidade.focus();
    } else {
      els.precoUnitario.blur();
      els.tipoItem.blur();
    }
    renderItens();
    toast("Item adicionado.");
  }

  async function buscarCnpj() {
    const tipo = els.documentoTipo.value;
    const digits = onlyDigits(els.documentoNumero.value);

    if (tipo !== "CNPJ") {
      toast("A busca automática funciona apenas para CNPJ.", true);
      return;
    }
    if (digits.length !== 14) {
      els.cnpjStatus.textContent = "CNPJ incompleto — digite os 14 dígitos.";
      els.cnpjStatus.className = "hint err";
      return;
    }

    els.btnBuscarCnpj.disabled = true;
    els.cnpjStatus.textContent = "Consultando Receita (BrasilAPI)...";
    els.cnpjStatus.className = "hint loading";

    try {
      const res = await fetch(`/api/cnpj/${digits}`);
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(data.detail || "CNPJ não encontrado.");
      }

      if (data.nome) els.clienteNome.value = data.nome;
      if (data.endereco) els.clienteEndereco.value = data.endereco;
      els.documentoNumero.value = data.cnpj || formatDocMask("CNPJ", digits);

      if (data.aviso) {
        els.cnpjStatus.textContent = data.aviso;
        els.cnpjStatus.className = "hint";
      } else {
        const sit = data.situacao ? ` · ${data.situacao}` : "";
        els.cnpjStatus.textContent = `Dados preenchidos automaticamente${sit}.`;
        els.cnpjStatus.className = "hint ok";
      }
      toast("Dados do CNPJ carregados.");
    } catch (err) {
      els.cnpjStatus.textContent = err.message || "Falha na consulta.";
      els.cnpjStatus.className = "hint err";
      toast(err.message || "Falha na consulta do CNPJ.", true);
    } finally {
      els.btnBuscarCnpj.disabled = false;
    }
  }

  function toIsoDate(value) {
    // input type=date already ISO; also accept dd/mm/yyyy
    if (/^\d{4}-\d{2}-\d{2}$/.test(value)) return value;
    const m = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(value);
    if (m) return `${m[3]}-${m[2]}-${m[1]}`;
    return value;
  }

  function formatDateBr(iso) {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso);
    if (!m) return iso;
    return `${m[3]}/${m[2]}/${m[1]}`;
  }

  async function gerarPdf(ev) {
    ev.preventDefault();
    if (!state.itens.length) {
      toast("Adicione pelo menos um item ao orçamento.", true);
      return;
    }
    if (!els.clienteNome.value.trim()) {
      toast("Informe o nome do cliente.", true);
      els.clienteNome.focus();
      return;
    }

    const rawDesc = String(els.descontoValor.value || "").trim();
    let desconto = rawDesc === "" ? 0 : parseNumber(rawDesc);
    if (!Number.isFinite(desconto) || desconto < 0) desconto = 0;
    const payload = {
      cliente: {
        nome: els.clienteNome.value.trim(),
        endereco: els.clienteEndereco.value.trim(),
        documento_tipo: els.documentoTipo.value,
        documento_numero: onlyDigits(els.documentoNumero.value),
      },
      gerais: {
        data: formatDateBr(toIsoDate(els.dataOrcamento.value)),
        prazo_entrega: String(els.prazoEntrega.value || "7"),
        forma_pagamento: els.formaPagamento.value.trim(),
        dados_pagamento: els.dadosPagamento.value.trim(),
        observacoes: els.observacoes.value.trim(),
        validade_dias: Number(els.validadeDias.value) || 7,
        desconto_tipo: els.descontoTipo.value,
        desconto_valor: desconto > 0 ? desconto : 0,
      },
      itens: state.itens,
    };

    els.btnGerarPdf.disabled = true;
    els.btnGerarPdf.textContent = "Gerando PDF...";

    try {
      const res = await fetch("/api/orcamento/pdf", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!res.ok) {
        let detail = "Erro ao gerar PDF.";
        try {
          const err = await res.json();
          detail = err.detail || detail;
        } catch {
          /* ignore */
        }
        throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
      }

      const rawBlob = await res.blob();
      const blob =
        rawBlob.type === "application/pdf"
          ? rawBlob
          : new Blob([rawBlob], { type: "application/pdf" });

      // Nome montado no cliente = idêntico ao digitado (mantém Ç, acentos etc.)
      const filename =
        montarNomePdf(payload.cliente.nome, payload.gerais.data) ||
        extrairNomeArquivo(res);

      await baixarPdf(blob, filename);

      loadProdutos();
    } catch (err) {
      toast(err.message || "Falha ao gerar PDF.", true);
    } finally {
      els.btnGerarPdf.disabled = false;
      els.btnGerarPdf.textContent = "Gerar PDF";
    }
  }

  function montarNomePdf(nomeCliente, dataBr) {
    let nome = String(nomeCliente || "Cliente").trim();
    // só remove caracteres proibidos em nome de arquivo
    nome = nome.replace(/[\\/:*?"<>|]/g, "").replace(/\s+/g, " ").trim() || "Cliente";

    let ymd = "";
    const m = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(String(dataBr || ""));
    if (m) ymd = `${m[3]}${m[2]}${m[1]}`;
    else ymd = new Date().toISOString().slice(0, 10).replace(/-/g, "");

    return `Orçamento_ACJ_${nome}_${ymd}.pdf`;
  }

  function extrairNomeArquivo(res) {
    const xName = res.headers.get("X-Filename");
    if (xName) {
      try {
        return decodeURIComponent(xName);
      } catch {
        /* ignore */
      }
    }

    const cd = res.headers.get("Content-Disposition") || "";
    const star = /filename\*\s*=\s*UTF-8''([^;]+)/i.exec(cd);
    if (star?.[1]) {
      try {
        return decodeURIComponent(star[1].trim().replace(/"/g, ""));
      } catch {
        /* ignore */
      }
    }

    return "";
  }

  async function baixarPdf(blob, filename) {
    const file = new File([blob], filename, {
      type: "application/pdf",
      lastModified: Date.now(),
    });

    // iOS/Android modernos: compartilha o ARQUIVO com o nome certo (com Ç)
    // Não enviar url/text — isso gerava o link estranho no compartilhar
    if (navigator.canShare && navigator.canShare({ files: [file] })) {
      try {
        await navigator.share({
          files: [file],
          title: filename.replace(/\.pdf$/i, ""),
        });
        toast("PDF compartilhado!");
        return;
      } catch (err) {
        if (err && err.name === "AbortError") return;
        // se falhar, cai no download abaixo
      }
    }

    const url = URL.createObjectURL(file);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.rel = "noopener";
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 4000);
    toast("PDF gerado com sucesso!");
  }

  function limparTudo() {
    if (state.itens.length && !confirm("Limpar todo o orçamento atual?")) return;
    state.itens = [];
    els.form.reset();
    els.dataOrcamento.value = new Date().toISOString().slice(0, 10);
    els.prazoEntrega.value = String(window.ACJ_CONFIG?.prazoPadrao || 7);
    els.validadeDias.value = String(window.ACJ_CONFIG?.validadePadrao || 15);
    els.formaPagamento.value = "PIX OU DINHEIRO";
    els.dadosPagamento.value = window.ACJ_CONFIG?.pixTexto || "";
    els.descontoTipo.value = "porcentagem";
    els.descontoValor.value = "";
    els.documentoTipo.value = "CNPJ";
    els.cnpjStatus.textContent = "";
    els.cnpjStatus.className = "hint";
    els.tipoItem.value = "";
    els.unidadeItem.value = "m²";
    closeProdutosList();
    renderItens();
    toast("Formulário limpo.");
  }

  // Events
  els.btnAddItem.addEventListener("click", addItem);
  els.btnBuscarCnpj.addEventListener("click", buscarCnpj);
  els.form.addEventListener("submit", gerarPdf);
  els.btnLimpar.addEventListener("click", limparTudo);
  els.descontoTipo.addEventListener("change", renderTotais);
  els.descontoValor.addEventListener("input", renderTotais);
  els.tipoItem.addEventListener("change", syncUnidadeFromProduto);
  els.tipoItem.addEventListener("blur", () => {
    setTimeout(() => {
      closeProdutosList();
      syncUnidadeFromProduto();
    }, 150);
  });

  els.tipoItem.addEventListener("focus", () => openProdutosList(true));
  els.tipoItem.addEventListener("input", () => openProdutosList(false));
  els.tipoItem.addEventListener("keydown", (e) => {
    const items = [...els.listaProdutos.querySelectorAll("li[data-nome]")];
    const active = els.listaProdutos.querySelector("li.active");
    let idx = items.indexOf(active);

    if (e.key === "ArrowDown") {
      e.preventDefault();
      if (els.listaProdutos.hidden) openProdutosList(true);
      idx = Math.min(items.length - 1, idx + 1);
      items.forEach((li, i) => li.classList.toggle("active", i === idx));
      items[idx]?.scrollIntoView({ block: "nearest" });
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      idx = Math.max(0, idx - 1);
      items.forEach((li, i) => li.classList.toggle("active", i === idx));
      items[idx]?.scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter" && active && !els.listaProdutos.hidden) {
      e.preventDefault();
      selectProduto(active.dataset.nome, active.dataset.unidade);
    } else if (e.key === "Escape") {
      closeProdutosList();
    }
  });

  els.btnToggleProdutos.addEventListener("mousedown", (e) => {
    e.preventDefault();
    if (els.listaProdutos.hidden) {
      openProdutosList(true);
      els.tipoItem.focus();
    } else {
      closeProdutosList();
    }
  });

  els.listaProdutos.addEventListener("mousedown", (e) => {
    const li = e.target.closest("li[data-nome]");
    if (!li) return;
    e.preventDefault();
    selectProduto(li.dataset.nome, li.dataset.unidade);
  });

  document.addEventListener("click", (e) => {
    if (!e.target.closest("#produtoCombo")) closeProdutosList();
  });

  els.documentoNumero.addEventListener("input", () => {
    const tipo = els.documentoTipo.value;
    els.documentoNumero.value = formatDocMask(tipo, els.documentoNumero.value);
    els.btnBuscarCnpj.style.display = tipo === "CNPJ" ? "" : "none";
  });

  els.documentoTipo.addEventListener("change", () => {
    els.documentoNumero.value = formatDocMask(
      els.documentoTipo.value,
      els.documentoNumero.value
    );
    els.btnBuscarCnpj.style.display =
      els.documentoTipo.value === "CNPJ" ? "" : "none";
    els.cnpjStatus.textContent = "";
  });

  els.documentoNumero.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      if (els.documentoTipo.value === "CNPJ") buscarCnpj();
    }
  });

  // Enter nos campos do item adiciona
  [els.quantidade, els.precoUnitario, els.descricaoAdicional].forEach((el) => {
    el.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        addItem();
      }
    });
  });

  function onRemoveClick(e) {
    const btn = e.target.closest("[data-remove]");
    if (!btn) return;
    const idx = Number(btn.getAttribute("data-remove"));
    if (!Number.isFinite(idx)) return;
    state.itens.splice(idx, 1);
    renderItens();
  }

  els.itensBody.addEventListener("click", onRemoveClick);
  if (els.itensCards) els.itensCards.addEventListener("click", onRemoveClick);

  window.addEventListener("resize", syncActionsHeight);
  if (window.visualViewport) {
    window.visualViewport.addEventListener("resize", syncActionsHeight);
  }
  syncActionsHeight();

  // Auto-busca CNPJ ao completar 14 dígitos
  els.documentoNumero.addEventListener("blur", () => {
    if (
      els.documentoTipo.value === "CNPJ" &&
      onlyDigits(els.documentoNumero.value).length === 14 &&
      !els.clienteNome.value.trim()
    ) {
      buscarCnpj();
    }
  });

  els.btnBuscarCnpj.style.display =
    els.documentoTipo.value === "CNPJ" ? "" : "none";

  loadProdutos();
  renderItens();
})();
