#!/usr/bin/env python3
"""gerar_estado.py — o estado.json do visualizador do genoma, DERIVADO de arquivos.

O visualizador e o instrumento do verificador independente: tudo que a tela
mostra sai deste arquivo, e tudo que este arquivo diz sai de arquivo publico,
com o SHA de onde saiu. Nenhum numero e escrito a mao, aqui ou na tela.

Fontes (todas publicas):
  - liceu-protocol, num checkout com historico e tags: o Event Registry, o
    VERSION e o proprio registry_checker do pacote, na TAG publicada mais
    recente e no main.
  - este repositorio: provas.json (o derivado do genoma).

O que NAO entra, de proposito: as nove condicoes do portao (exigem execucao,
recibo e falsificador, que nenhum arquivo carrega), a epoca de autoridade
vigente (vive no runtime do CORE, nao em arquivo) e qualquer data de
"agora". O carimbo e o commit e a data do commit de cada fonte, para que
gerar duas vezes do mesmo par de commits de o MESMO arquivo: e isso que deixa
a CI reprovar o estado.json editado a mao.

Uso:
  python scripts/gerar_estado.py --protocolo <checkout do liceu-protocol> [--saida estado.json]
  python scripts/gerar_estado.py --protocolo <dir> --conferir     # 1 se o commitado difere
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[1]
NAO_EDITAR = ("ARTEFATO GERADO por scripts/gerar_estado.py -- NAO EDITAR. A CI regenera e "
              "reprova o commit em que este arquivo difere do derivado.")
IMPLEMENTED = "IMPLEMENTED"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


def _ultima_tag(repo: Path) -> str | None:
    tags = _git(repo, "tag", "--list", "v*", "--sort=-v:refname").splitlines()
    return tags[0] if tags else None


def _versao(texto: str) -> dict:
    out = {}
    for linha in texto.splitlines():
        if "=" in linha and not linha.startswith("#"):
            k, v = linha.split("=", 1)
            if k in ("conformance_kit", "registry_checker", "federation_sdk", "constitution", "package_date"):
                out[k] = v.strip()
    return out


def particao(eventos: dict) -> dict:
    """5 posicoes + antecedentes + fora da cadeia = total. O denominador do teto e
    len(posicoes), lido do registro (R0J): nunca uma constante."""
    posicoes = sorted((e["posicao_na_cadeia"], k) for k, e in eventos.items()
                      if e.get("posicao_na_cadeia") is not None)
    antecedentes = sorted(k for k, e in eventos.items()
                          if e.get("posicao_na_cadeia") is None and e.get("precede_elo") is not None)
    fora = sorted(k for k, e in eventos.items()
                  if e.get("posicao_na_cadeia") is None and e.get("precede_elo") is None)
    return {"posicoes": len(posicoes), "antecedentes": len(antecedentes),
            "fora_da_cadeia": len(fora), "total": len(eventos),
            "ordem": [k for _, k in posicoes]}


def verificador(pasta_kit: Path) -> dict:
    """Roda o registry_checker DO PROPRIO pacote. N sustentadas de M verificadas fica
    SEPARADO de K detectores disparados (R06): os dois nunca se somam."""
    with tempfile.TemporaryDirectory() as tmp:
        saida = Path(tmp) / "rc.json"
        proc = subprocess.run([sys.executable, "liceu_registry_check.py", "--json", str(saida)],
                              cwd=pasta_kit, capture_output=True, text=True)
        if not saida.is_file():
            return {"executado": False, "motivo": f"o checker nao escreveu o JSON (saida {proc.returncode})"}
        rc = json.loads(saida.read_text(encoding="utf-8"))
    niveis = [i["nivel"].strip() for i in rc["itens"]]
    return {
        "executado": True,
        "registry_checker": rc["lineage"]["registry_checker_version"],
        "propriedades_sustentadas": sum(1 for n in niveis if n == "OK"),
        "verificadas": len(niveis),
        "detectores_disparados": sum(1 for n in niveis if n != "OK"),
        "disparados_por_nivel": {n: niveis.count(n) for n in sorted(set(niveis)) if n != "OK"},
    }


def ref_do_protocolo(repo: Path, ref: str) -> dict:
    commit = _git(repo, "rev-parse", f"{ref}^{{commit}}")
    with tempfile.TemporaryDirectory() as tmp:
        arquivo = subprocess.run(["git", "-C", str(repo), "archive", "--format=tar", commit, "liceu_protocol"],
                                 check=True, capture_output=True).stdout
        with tarfile.open(fileobj=io.BytesIO(arquivo)) as t:
            t.extractall(tmp, filter="data")
        kit = Path(tmp) / "liceu_protocol"
        reg = yaml.safe_load((kit / "liceu_event_registry.yaml").read_text(encoding="utf-8"))
        eventos = reg["events"]
        part = particao(eventos)
        lista = []
        for k, e in eventos.items():
            lista.append({
                "event_type": k,
                "implementation_status": e.get("implementation_status"),
                "posicao_na_cadeia": e.get("posicao_na_cadeia"),
                "precede_elo": e.get("precede_elo"),
                "natureza": e.get("natureza"),
                "conformance_tests": len(e.get("conformance_tests") or []),
            })
        implementados = sum(1 for k in part["ordem"] if eventos[k].get("implementation_status") == IMPLEMENTED)
        out = {
            "ref": ref,
            "commit": commit,
            "commit_data": _git(repo, "log", "-1", "--format=%cI", commit),
            "versao": _versao((kit / "VERSION").read_text(encoding="utf-8")),
            "event_registry_versao": (reg.get("meta") or {}).get("versao"),
            "particao": part,
            "teto": {"implementados_nas_posicoes": implementados, "posicoes": part["posicoes"]},
            "eventos": lista,
            "verificador": verificador(kit),
        }
    return out


def provas(arq: Path) -> dict:
    if not arq.is_file():
        return {"medido": False}
    b = arq.read_bytes().replace(b"\r\n", b"\n")
    d = json.loads(b)
    mec = [p.get("mechanism") or {} for p in d]
    return {
        "medido": True,
        "sha256": hashlib.sha256(b).hexdigest(),
        "registros": len(d),
        "com_reexecuted_at": sum(1 for m in mec if m.get("reexecuted_at")),
        "com_attested_by": sum(1 for m in mec if m.get("attested_by")),
    }


def gerar(protocolo: Path, raiz: Path | None = None, tag: str | None = None, main: str | None = None,
          provas_arq: Path | None = None) -> dict:
    """tag/main fixam os refs (o ANTES do portao); sem eles, a tag mais recente e o main."""
    raiz = raiz or RAIZ
    tag = tag or _ultima_tag(protocolo)
    main = main or ("origin/main" if _tem(protocolo, "origin/main") else "main")
    return {
        "_NAO_EDITAR": NAO_EDITAR,
        "esquema": "liceu.visualizador.estado/1",
        "protocolo": {
            "origem": "https://github.com/laverssiera/liceu-protocol",
            "tag_publicada": ref_do_protocolo(protocolo, tag) if tag else None,
            "main": {**ref_do_protocolo(protocolo, main), "ref": "main"},
        },
        "provas": provas(provas_arq or raiz / "provas.json"),
        "autoridade": {
            "epoca_vigente": None,
            "por_que_nulo": "a epoca vive no runtime do CORE, nao em arquivo publico: o gerador nao a alcanca",
        },
        "nao_derivado": ["as nove condicoes do portao", "a epoca de autoridade vigente",
                         "o contador substantivo PROVEN (vive no genoma privado)"],
    }


def _tem(repo: Path, ref: str) -> bool:
    return subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "-q", ref],
                          capture_output=True).returncode == 0


def serializar(estado: dict) -> str:
    return json.dumps(estado, ensure_ascii=False, indent=2, sort_keys=False) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--protocolo", type=Path, required=True)
    ap.add_argument("--saida", type=Path, default=RAIZ / "estado.json")
    ap.add_argument("--conferir", action="store_true")
    ap.add_argument("--tag", help="fixa a tag publicada (o ANTES do portao)")
    ap.add_argument("--main", help="fixa o commit do main do protocolo")
    ap.add_argument("--provas", type=Path, help="provas.json de outro commit do manifesto")
    a = ap.parse_args(argv)
    novo = serializar(gerar(a.protocolo, tag=a.tag, main=a.main, provas_arq=a.provas))
    if a.conferir:
        atual = a.saida.read_text(encoding="utf-8").replace("\r\n", "\n") if a.saida.is_file() else None
        if atual != novo:
            print("O estado.json COMMITADO NAO E O DERIVADO: edicao a mao ou fonte que mudou "
                  "(nova tag do protocolo?). Regere: python scripts/gerar_estado.py --protocolo <dir>")
            return 1
        print("estado.json confere com o derivado")
        return 0
    a.saida.write_text(novo, encoding="utf-8", newline="\n")
    print(f"estado.json escrito: {a.saida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
