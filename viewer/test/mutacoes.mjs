// Bloco C — teste de mutacao das regras da interface.
//
// Cada regra tem (a) um teste que muda o ESTADO e confere a TELA, e (b) uma ou
// mais sabotagens: o mesmo render com UMA guarda trocada por uma versao sem
// ela. O teste so conta se passar com a guarda e FALHAR em cada sabotagem.
// Teste positivo sozinho nao conta para nenhuma regra.
//
// Roda igual no node (test/run.mjs, na CI) e no navegador (test/index.html).

import { render, AUXILIARES, esc } from "../app.js";

const TRAVESSAO = "—";

function estadoBase() {
  const ev = (event_type, implementation_status, posicao_na_cadeia, precede_elo = null) =>
    ({ event_type, implementation_status, posicao_na_cadeia, precede_elo, natureza: null, conformance_tests: 0 });
  const ref = {
    ref: "v9.9.9", commit: "a".repeat(40), commit_data: "2026-01-01T00:00:00+00:00",
    versao: { conformance_kit: "9.9.9", package_date: "2026-01-01" },
    particao: { posicoes: 5, antecedentes: 1, fora_da_cadeia: 1, total: 7 },
    teto: { implementados_nas_posicoes: 1, posicoes: 5 },
    eventos: [
      ev("x.elo1", "IMPLEMENTED", 1), ev("x.elo2", "DECLARED_BUT_NOT_IMPLEMENTED", 2),
      ev("x.elo3", "DECLARED_WRONG_OWNER", 3), ev("x.elo4", "DECLARED_BUT_NOT_IMPLEMENTED", 4),
      ev("x.elo5", "NAO_INICIADA", 5), ev("x.antes", "DECLARED_BUT_NOT_IMPLEMENTED", null, 1),
      ev("x.fora", "EMITIDO_COMO_AUDITORIA_NAO_COMO_FATO", null),
    ],
    verificador: { executado: true, propriedades_sustentadas: 20, verificadas: 24, detectores_disparados: 4 },
  };
  return {
    protocolo: { tag_publicada: structuredClone(ref), main: structuredClone(ref) },
    provas: { medido: true, sha256: "b".repeat(64), registros: 83, com_reexecuted_at: 26, com_attested_by: 26 },
    autoridade: { epoca_vigente: null },
    nao_derivado: ["as nove condicoes"],
  };
}

const clone = (o) => structuredClone(o);
const comAux = (troca) => ({ ...AUXILIARES, ...troca });
function primeiro(html, re) { const m = html.match(re); return m ? m[1] : null; }
// O item do evento na ULTIMA ref da tela (o main, que e o que os testes mutam).
function itemDo(html, evento) {
  const todos = [...html.matchAll(new RegExp(`(<li class="evento [^"]*"[^>]*>(?:(?!</li>).)*${evento}(?:(?!</li>).)*</li>)`, "g"))];
  return todos.length ? todos[todos.length - 1][1] : null;
}
function exige(cond, msg) { if (!cond) throw new Error(msg); }

// ---- as seis regras: cada uma recebe o conjunto de auxiliares a usar ----

const REGRAS = {
  // R03: trocar o implementation_status muda a FORMA (classe e chip), nao so o texto.
  R03(h) {
    const a = clone(estadoBase()), b = clone(estadoBase());
    b.protocolo.main.eventos[1].implementation_status = "IMPLEMENTED";
    const ia = itemDo(render(a, null, h), "x.elo2"), ib = itemDo(render(b, null, h), "x.elo2");
    const classe = (s) => primeiro(s, /class="evento ([^"]*)"/);
    const chip = (s) => primeiro(s, /<span class="chip">([^<]*)<\/span>/);
    exige(classe(ia) !== classe(ib), `a classe da borda nao mudou (${classe(ia)})`);
    exige(chip(ia) !== chip(ib), `o rotulo do chip nao mudou (${chip(ia)})`);
  },

  // R06: um detector a mais, sem mudar propriedade sustentada -> a tela muda, e
  // muda SO no elemento de K: N de M fica igual e nao absorve o K.
  R06(h) {
    const a = clone(estadoBase()), b = clone(estadoBase());
    b.protocolo.main.verificador.detectores_disparados += 1;
    const ha = render(a, null, h), hb = render(b, null, h);
    exige(ha !== hb, "um detector disparou e a tela nao mudou");
    const nm = (s) => [...s.matchAll(/<span data-verif="nm">(.*?)<\/span><span data-verif="k">/g)].map((m) => m[1]);
    const k = (s) => [...s.matchAll(/<span data-verif="k">(.*?)<\/span><\/div>/g)].map((m) => m[1]);
    exige(nm(ha).length === 2 && k(ha).length === 2, "N de M e K nao estao em elementos separados");
    exige(nm(ha)[1] === nm(hb)[1], "N de M mudou quando so o detector mudou: estao somados");
    exige(k(ha)[1] !== k(hb)[1], "o elemento de K nao mudou");
  },

  // R02 e R05, nas DUAS direcoes: campo ausente -> travessao; campo 0 -> "0".
  R02_R05(h) {
    const a = clone(estadoBase());
    delete a.provas.com_attested_by;
    const ha = render(a, null, h);
    const trecho = (s) => primeiro(s, /com reexecuted_at; (.*?) com attested_by/);
    exige(trecho(ha) && trecho(ha).includes(TRAVESSAO) && trecho(ha).includes('data-vazio="1"'),
          `campo ausente nao virou travessao: ${trecho(ha)}`);
    exige(!/>0</.test(trecho(ha)), "campo ausente virou zero");
    const b = clone(estadoBase());
    b.provas.com_attested_by = 0;
    const hb = render(b, null, h);
    exige(/<span class="mono">0<\/span>/.test(trecho(hb)), `zero legitimo nao foi escrito como 0: ${trecho(hb)}`);
    exige(!trecho(hb).includes(TRAVESSAO), "zero legitimo virou travessao");
  },

  // R07: sem estado.json, a barra de proveniencia APARECE e diz que nada foi medido.
  R07(h) {
    const html = render(null, "HTTP 404", h);
    exige(/<footer class="prov"[^>]*data-prov="vazio"/.test(html), "sem estado a barra sumiu");
    exige(html.includes("nada medido"), "a barra nao diz que nada foi medido");
    exige(/<footer class="prov"[^>]*data-prov="cheio"/.test(render(estadoBase(), null, h)), "com estado a barra nao aparece cheia");
  },

  // R04: com epoca vigente o dourado aparece; sem ela, some. Hoje: sem.
  R04(h) {
    const sem = render(estadoBase(), null, h);
    exige(!/\bouro\b/.test(sem), "dourado sem autoridade estabelecida");
    const c = clone(estadoBase());
    c.autoridade.epoca_vigente = 7;
    const com = render(c, null, h);
    exige(/class="epoca ouro"/.test(com), "epoca vigente e o dourado nao apareceu");
    exige(com.includes('<span class="mono">7</span>'), "a epoca vigente nao foi escrita");
  },

  // Denominador: mudar o numero de posicoes declaradas muda o denominador do teto.
  DENOMINADOR(h) {
    const a = clone(estadoBase());
    a.protocolo.main.teto.posicoes = 6;
    a.protocolo.main.particao.posicoes = 6;
    const html = render(a, null, h);
    const tetos = [...html.matchAll(/<span data-teto="1">(.*?)<\/span><\/span>/g)].map((m) => m[1]);
    exige(tetos.length === 2, "teto nao encontrado nas duas refs");
    exige(/\/<span class="mono">6$/.test(tetos[1]), `o denominador nao acompanhou o registro: ${tetos[1]}`);
    exige(/\/<span class="mono">5$/.test(tetos[0]), "a outra ref perdeu o proprio denominador");
  },
};

// ---- as sabotagens: a guarda de cada regra removida ----

const SABOTAGENS = {
  R03: [["a forma ignora o estado (decora)", { forma: () => ["st-declarado", "DECLARADO"] }]],
  R06: [["N e K somados num elemento so", {
    verificador: (v) => `<div class="verif"><span data-verif="nm">sustentadas ${AUXILIARES.campo(v.propriedades_sustentadas + v.detectores_disparados)} de ${AUXILIARES.campo(v.verificadas + v.detectores_disparados)} verificadas</span><span data-verif="k">detectores disparados ${AUXILIARES.campo(null)}</span></div>`,
  }]],
  R02_R05: [
    ["ausente vira zero", { campo: (v) => `<span class="mono">${esc(v ?? 0)}</span>` }],
    ["sempre travessao (nunca escreve numero)", { campo: () => `<span class="mono vazio" data-vazio="1">${TRAVESSAO}</span>` }],
  ],
  R07: [["a barra some quando falta dado", { barra: (estado, erro) => (estado ? AUXILIARES.barra(estado, erro) : "") }]],
  R04: [["dourado sempre", { epoca: (a) => `<span class="epoca ouro">epoca de autoridade: ${AUXILIARES.campo(a && a.epoca_vigente)}</span>` }]],
  DENOMINADOR: [["denominador escrito a mao", {
    teto: (t) => `<span data-teto="1">teto ${AUXILIARES.campo(t.implementados_nas_posicoes)}/${AUXILIARES.campo(5)}</span>`,
  }]],
};

export function executar() {
  const linhas = [];
  let ok = true;
  for (const [regra, teste] of Object.entries(REGRAS)) {
    try { teste(AUXILIARES); linhas.push(`OK    ${regra}: passa com a guarda`); }
    catch (e) { ok = false; linhas.push(`FALHA ${regra}: falhou COM a guarda: ${e.message}`); }
    for (const [nome, troca] of SABOTAGENS[regra] || []) {
      let pegou = false, porque = "";
      try { teste(comAux(troca)); } catch (e) { pegou = true; porque = e.message; }
      if (pegou) linhas.push(`OK    ${regra}: sem a guarda (${nome}) o teste FALHA: ${porque}`);
      else { ok = false; linhas.push(`FALHA ${regra}: sem a guarda (${nome}) o teste PASSOU: nao mede nada`); }
    }
    if (!(SABOTAGENS[regra] || []).length) { ok = false; linhas.push(`FALHA ${regra}: sem sabotagem, teste positivo sozinho nao conta`); }
  }
  // R01: somente leitura. Nenhum controle que aja.
  const html = render(estadoBase());
  if (/<(button|form|input|select|textarea)\b|<a\s/i.test(html)) { ok = false; linhas.push("FALHA R01: a tela tem controle que age"); }
  else linhas.push("OK    R01: nenhum botao, formulario ou link na tela");
  return { ok, linhas };
}
