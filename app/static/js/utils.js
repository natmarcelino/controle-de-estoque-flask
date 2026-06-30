// static/js/utils.js
// Funções utilitárias compartilhadas por TODOS os templates.
// Carregado pelo base.html antes dos scripts específicos de cada página.

// ============================================================
// apiFetch — wrapper sobre fetch() que trata erros automaticamente
// ============================================================
/**
 * Faz uma requisição à API e retorna o JSON parseado.
 * Em caso de erro HTTP ou de rede, exibe a mensagem de erro e retorna null.
 * Para respostas 204 (sem body), retorna true.
 *
 * @param {string} url      - URL do endpoint
 * @param {object} opcoes   - Opções do fetch (method, headers, body, etc.)
 * @returns {object|null}   - Dados JSON ou null em caso de erro
 */
async function apiFetch(url, opcoes = {}) {
  try {
    const resp = await fetch(url, opcoes);

    // 204 No Content — sucesso sem body (ex: DELETE)
    if (resp.status === 204) return true;

    const dados = await resp.json();

    if (!resp.ok) {
      // A API retorna { "erro": "...", "detalhe": "..." }
      const msg = dados.detalhe || dados.erro || `Erro ${resp.status}`;
      exibirMensagem(msg, "erro");
      return null;
    }

    return dados;

  } catch (err) {
    // Erro de rede ou JSON inválido
    exibirMensagem("Erro de comunicação com o servidor: " + err.message, "erro");
    return null;
  }
}

// ============================================================
// exibirMensagem — mostra feedback de sucesso ou erro
// ============================================================
/**
 * Exibe uma mensagem flutuante no canto da tela por 4 segundos.
 *
 * @param {string} texto  - Texto a exibir
 * @param {string} tipo   - "sucesso" ou "erro"
 */
function exibirMensagem(texto, tipo = "sucesso") {
  const el = document.getElementById("mensagem-global");
  el.textContent = texto;
  el.className = `mensagem ${tipo}`; // remove "hidden", aplica classe de cor
  el.style.display = "block";

  // Esconde automaticamente após 4 segundos
  clearTimeout(el._timeout);
  el._timeout = setTimeout(() => {
    el.style.display = "none";
  }, 4000);
}

// ============================================================
// renderizarPaginacao — gera botões de página numa div
// ============================================================
/**
 * Renderiza controles de paginação simples.
 *
 * @param {string}   divId      - ID do elemento onde inserir os botões
 * @param {number}   paginaAtual
 * @param {number}   totalPaginas
 * @param {function} callback   - Função a chamar com o número da página
 */
function renderizarPaginacao(divId, paginaAtual, totalPaginas, callback) {
  const div = document.getElementById(divId);
  if (totalPaginas <= 1) {
    div.innerHTML = "";
    return;
  }

  let html = "";

  // Botão "Anterior"
  if (paginaAtual > 1) {
    html += `<button onclick="(${callback})(${paginaAtual - 1})">‹ Anterior</button>`;
  }

  // Números de página — mostra no máximo 7 páginas ao redor da atual
  const inicio = Math.max(1, paginaAtual - 3);
  const fim    = Math.min(totalPaginas, paginaAtual + 3);

  for (let i = inicio; i <= fim; i++) {
    html += `<button class="${i === paginaAtual ? "ativa" : ""}" onclick="(${callback})(${i})">${i}</button>`;
  }

  // Botão "Próxima"
  if (paginaAtual < totalPaginas) {
    html += `<button onclick="(${callback})(${paginaAtual + 1})">Próxima ›</button>`;
  }

  div.innerHTML = html;
}

// ============================================================
// formatarData — converte string ISO 8601 para formato legível em pt-BR
// ============================================================
/**
 * @param {string} isoStr - Data/hora em formato ISO 8601
 * @returns {string}      - Formato "DD/MM/YYYY HH:MM" (horário local do navegador)
 */
function formatarData(isoStr) {
  if (!isoStr) return "—";
  try {
    const d = new Date(isoStr);
    return d.toLocaleString("pt-BR", {
      day: "2-digit", month: "2-digit", year: "numeric",
      hour: "2-digit", minute: "2-digit",
    });
  } catch {
    return isoStr; // fallback: retorna o string original
  }
}
