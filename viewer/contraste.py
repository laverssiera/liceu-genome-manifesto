#!/usr/bin/env python3
"""contraste.py — contraste MEDIDO de cada par token-sobre-token que a tela usa.

WCAG 2.2 AA: 4,5:1 para texto normal (1.4.3), 3:1 para componente de interface
e estado (1.4.11). Os valores vem de viewer/tokens.css; os pares, do uso real
em viewer/estilo.css, declarados abaixo com o seletor que os usa. Sai 1 se um
par cair abaixo do minimo da sua classe. O minimo NAO se move para a paleta
caber: par que reprova e achado, e o conserto e decisao do titular.

Borda de painel (.ref, .topo, .prov) em steel e DIVISOR decorativo: nao
identifica componente nem estado, e por isso nao entra em 1.4.11. Fica listada
como DECORATIVA, com a razao medida, para nao sumir da tabela.

  python viewer/contraste.py            tabela + veredito
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MINIMO = {"texto": 4.5, "componente": 3.0}

# (frente, fundo, classe, onde e usado)
PARES = [
    ("white", "obsidian", "texto", "body: texto primario"),
    ("white", "graphite", "texto", ".ref, .topo, .prov: todo texto em painel, chips inclusive"),
    ("verified", "graphite", "componente", ".st-implementado: borda do item e do chip"),
    ("attention", "graphite", "componente", ".st-declarado: borda do item e do chip"),
    ("blocked", "graphite", "componente", ".st-dono-errado, .st-desconhecido, .vazio, .vermelho: borda/sublinhado"),
    ("blocked", "obsidian", "componente", ".vazio fora de painel"),
    ("slate", "graphite", "componente", ".evento e .chip neutros (nao iniciada, auditoria): borda"),
    ("authority", "graphite", "componente", ".epoca.ouro: borda (so com epoca vigente, R04)"),
    ("white", "graphite", "componente", ":focus-visible: contorno do foco"),
    ("steel", "graphite", "decorativa", ".ref, .topo, .prov: divisor de painel"),
]


def tokens() -> dict[str, str]:
    css = (AQUI / "tokens.css").read_text(encoding="utf-8")
    return {m[1]: m[2] for m in re.finditer(r"--liceu-([a-z-]+):\s*(#[0-9A-Fa-f]{6})", css)}


def luminancia(hexa: str) -> float:
    def canal(c: float) -> float:
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hexa[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * canal(r) + 0.7152 * canal(g) + 0.0722 * canal(b)


def razao(a: str, b: str) -> float:
    la, lb = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def medir() -> list[dict]:
    t = tokens()
    linhas = []
    for frente, fundo, classe, onde in PARES:
        r = razao(t[frente], t[fundo])
        minimo = MINIMO.get(classe)
        veredito = "DECORATIVA" if minimo is None else ("PASSA" if r >= minimo else "REPROVA")
        linhas.append({"par": f"{frente} / {fundo}", "razao": r, "classe": classe,
                       "minimo": minimo, "veredito": veredito, "onde": onde})
    return linhas


def main() -> int:
    linhas = medir()
    print(f"{'par':24} {'razao':>8}  {'classe':11} {'minimo':>6}  veredito    onde")
    for l in linhas:
        m = f"{l['minimo']:.1f}" if l["minimo"] else "-"
        print(f"{l['par']:24} {l['razao']:7.2f}:1  {l['classe']:11} {m:>6}  {l['veredito']:10}  {l['onde']}")
    ruins = [l for l in linhas if l["veredito"] == "REPROVA"]
    print(f"\n{len(linhas) - len(ruins)} de {len(linhas)} pares sem reprovacao; {len(ruins)} reprovados")
    return 1 if ruins else 0


if __name__ == "__main__":
    raise SystemExit(main())
