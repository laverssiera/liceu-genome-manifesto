// Visualizador do genoma — o instrumento do verificador independente.
//
// SOMENTE LEITURA (R01): nenhum botao, nenhum formulario, nenhum link que aja.
// TUDO vem de ../estado.json por fetch relativo: nenhum numero mora neste
// arquivo nem no HTML. render() e funcao pura (estado -> HTML) e recebe os
// auxiliares como parametro, para que o teste de mutacao troque UMA guarda por
// uma versao sem ela e prove que o teste da regra falha.

const TRAVESSAO = "—";

export function esc(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

// R02 / R05 — ausencia se declara: travessao, nunca exemplo, nunca zero.
// Zero so quando o valor e de fato 0.
export function campo(v) {
  if (v === undefined || v === null || v === "") {
    return `<span class="mono vazio" data-vazio="1">${TRAVESSAO}</span>`;
  }
  return `<span class="mono">${esc(v)}</span>`;
}

// R03 — a FORMA segue o estado de implementacao lido do registro: classe da
// borda e rotulo do chip. Estado desconhecido nao vira estado conhecido.
const FORMAS = {
  IMPLEMENTED: ["st-implementado", "IMPLEMENTADO"],
  DECLARED_BUT_NOT_IMPLEMENTED: ["st-declarado", "DECLARADO"],
  DECLARED_WRONG_OWNER: ["st-dono-errado", "DONO ERRADO"],
  NAO_INICIADA: ["st-nao-iniciada", "NAO INICIADA"],
  EMITIDO_COMO_AUDITORIA_NAO_COMO_FATO: ["st-auditoria", "AUDITORIA"],
};
export function forma(status) {
  return FORMAS[status] || ["st-desconhecido", status ? String(status) : TRAVESSAO];
}

// R04 — dourado so onde ha autoridade estabelecida. Sem epoca vigente, nenhum
// elemento recebe a classe que pinta de dourado.
export function epoca(autoridade) {
  const e = autoridade ? autoridade.epoca_vigente : null;
  if (e === undefined || e === null) {
    return `<span class="epoca">epoca de autoridade: <b>nao estabelecida</b></span>`;
  }
  return `<span class="epoca ouro">epoca de autoridade: ${campo(e)}</span>`;
}

// R06 — N sustentadas de M verificadas fica SEPARADO de K detectores
// disparados. Os dois nunca se somam no mesmo elemento.
export function verificador(v) {
  if (!v || !v.executado) {
    return `<div class="verif"><span data-verif="nm">sustentadas ${campo(null)}</span>` +
      `<span data-verif="k">detectores disparados ${campo(null)}</span></div>`;
  }
  return `<div class="verif">` +
    `<span data-verif="nm">sustentadas ${campo(v.propriedades_sustentadas)} de ${campo(v.verificadas)} verificadas</span>` +
    `<span data-verif="k">detectores disparados ${campo(v.detectores_disparados)}</span>` +
    `</div>`;
}

// O denominador do teto e o numero de posicoes DECLARADAS no registro, lido do
// estado (R0J): nunca uma constante na tela.
export function teto(t) {
  if (!t) return `<span data-teto="1">teto ${campo(null)}</span>`;
  return `<span data-teto="1">teto ${campo(t.implementados_nas_posicoes)}/${campo(t.posicoes)}</span>`;
}

// R07 — a barra de proveniencia existe SEMPRE. Sem estado, ela diz que nada
// foi medido; nunca some.
export function barra(estado, erro) {
  if (!estado) {
    return `<footer class="prov" role="contentinfo" data-prov="vazio">` +
      `<span class="vermelho">nada medido</span>: estado.json ausente ou ilegivel` +
      (erro ? ` (${esc(erro)})` : "") + `</footer>`;
  }
  const p = estado.protocolo || {};
  const tag = p.tag_publicada || {};
  const main = p.main || {};
  const pr = estado.provas || {};
  return `<footer class="prov" role="contentinfo" data-prov="cheio">` +
    `<span>protocolo tag ${campo(tag.ref)} @ ${campo(tag.commit && tag.commit.slice(0, 7))}</span>` +
    `<span>main @ ${campo(main.commit && main.commit.slice(0, 7))} de ${campo(main.commit_data)}</span>` +
    `<span>provas.json sha256 ${campo(pr.sha256 && pr.sha256.slice(0, 12))}</span>` +
    `<span>gerado por scripts/gerar_estado.py</span>` +
    `</footer>`;
}

export const AUXILIARES = { campo, forma, epoca, verificador, teto, barra };

// Fora da cadeia nao e dado ausente: posicao nula com precede_elo e
// antecedente; sem os dois, o lugar e a natureza declarada no registro.
function lugar(e, h) {
  if (e.posicao_na_cadeia !== null && e.posicao_na_cadeia !== undefined) {
    return `<span class="pos">posicao ${h.campo(e.posicao_na_cadeia)}</span>`;
  }
  if (e.precede_elo !== null && e.precede_elo !== undefined) {
    return `<span class="pos">precede o elo ${h.campo(e.precede_elo)}</span>`;
  }
  return `<span class="pos">natureza ${h.campo(e.natureza)}</span>`;
}

function evento(e, h) {
  const [classe, rotulo] = h.forma(e.implementation_status);
  return `<li class="evento ${classe}" data-status="${esc(e.implementation_status ?? "")}">` +
    `<span class="chip">${esc(rotulo)}</span> ` +
    `<span class="mono">${esc(e.event_type)}</span> ` +
    lugar(e, h) +
    `</li>`;
}

function blocoRef(nome, r, h) {
  if (!r) return `<section class="ref"><h2>${esc(nome)}</h2><p>${h.campo(null)}</p></section>`;
  const part = r.particao || {};
  const naCadeia = (r.eventos || []).filter((e) => e.posicao_na_cadeia !== null && e.posicao_na_cadeia !== undefined)
    .sort((a, b) => a.posicao_na_cadeia - b.posicao_na_cadeia);
  const antes = (r.eventos || []).filter((e) => (e.posicao_na_cadeia ?? null) === null && (e.precede_elo ?? null) !== null);
  const fora = (r.eventos || []).filter((e) => (e.posicao_na_cadeia ?? null) === null && (e.precede_elo ?? null) === null);
  const v = r.versao || {};
  return `<section class="ref" aria-labelledby="h-${esc(nome)}">` +
    `<h2 id="h-${esc(nome)}">${esc(nome)}: ${h.campo(r.ref)} <span class="dim">kit ${h.campo(v.conformance_kit)}, package_date ${h.campo(v.package_date)}</span></h2>` +
    `<p class="numeros">${h.teto(r.teto)} <span>particao ${h.campo(part.posicoes)} posicoes + ${h.campo(part.antecedentes)} antecedentes + ${h.campo(part.fora_da_cadeia)} fora = ${h.campo(part.total)}</span></p>` +
    h.verificador(r.verificador) +
    `<h3>cadeia</h3><ol class="cadeia">${naCadeia.map((e) => evento(e, h)).join("")}</ol>` +
    `<h3>antecedentes</h3><ul>${antes.map((e) => evento(e, h)).join("")}</ul>` +
    `<h3>fora da cadeia</h3><ul>${fora.map((e) => evento(e, h)).join("")}</ul>` +
    `</section>`;
}

export function render(estado, erro = null, h = AUXILIARES) {
  if (!estado) {
    return `<main><p>${h.campo(null)}</p></main>` + h.barra(null, erro);
  }
  const p = estado.protocolo || {};
  const pr = estado.provas || {};
  return `<header class="topo"><h1>Genoma LICEU: o que o registro diz</h1>${h.epoca(estado.autoridade)}</header>` +
    `<main>` +
    blocoRef("tag publicada", p.tag_publicada, h) +
    blocoRef("main", p.main, h) +
    `<section class="ref"><h2>provas no manifesto</h2>` +
    `<p>${h.campo(pr.registros)} registros; ${h.campo(pr.com_reexecuted_at)} com reexecuted_at; ${h.campo(pr.com_attested_by)} com attested_by</p></section>` +
    `<section class="ref"><h2>informado, nao derivado</h2><p>Nada disto sai do gerador e nada disto se soma ao que sai: ` +
    `${(estado.nao_derivado || []).map(esc).join("; ") || h.campo(null)}.</p></section>` +
    `</main>` + h.barra(estado, null);
}

export async function montar(raiz, url = "../estado.json") {
  let estado = null, erro = null;
  try {
    const r = await fetch(url, { cache: "no-store" });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    estado = await r.json();
  } catch (e) {
    erro = e.message;
  }
  raiz.innerHTML = render(estado, erro);
}
