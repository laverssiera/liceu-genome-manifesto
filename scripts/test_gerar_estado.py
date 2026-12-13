"""Testes do gerador, com a mutacao de cada guarda (Blocos A e C).

  python -m unittest scripts/test_gerar_estado.py

Um protocolo FALSO, em git temporario, faz o papel do liceu-protocol: o teste
nao depende de rede nem do conteudo real do registro.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gerar_estado as ge  # noqa: E402

CHECKER_FALSO = '''import json, sys
saida = sys.argv[sys.argv.index("--json") + 1]
json.dump({"lineage": {"registry_checker_version": "0.0.0"},
           "itens": [{"nivel": "OK"}, {"nivel": "OK"}, {"nivel": "AVISO"}]}, open(saida, "w"))
'''


def _evento(pos=None, precede=None, status="DECLARED_BUT_NOT_IMPLEMENTED"):
    return {"posicao_na_cadeia": pos, "precede_elo": precede, "implementation_status": status}


def protocolo_falso(raiz: Path, posicoes: int, implementados: int = 1, tag: str = "v0.1.0") -> Path:
    repo = raiz / "protocolo"
    kit = repo / "liceu_protocol"
    kit.mkdir(parents=True)
    eventos = {f"x.elo{i}": _evento(i, status="IMPLEMENTED" if i <= implementados else "DECLARED_BUT_NOT_IMPLEMENTED")
               for i in range(1, posicoes + 1)}
    eventos["x.antes"] = _evento(precede=1)
    eventos["x.fora"] = _evento()
    import yaml
    (kit / "liceu_event_registry.yaml").write_text(yaml.safe_dump({"meta": {"versao": "1.0.0"}, "events": eventos}),
                                                   encoding="utf-8")
    (kit / "VERSION").write_text("conformance_kit=0.1.0\npackage_date=2026-01-01\n", encoding="utf-8")
    (kit / "liceu_registry_check.py").write_text(CHECKER_FALSO, encoding="utf-8")
    g = lambda *a: subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)  # noqa: E731
    g("init", "-q", "-b", "main")
    g("-c", "user.name=t", "-c", "user.email=t@t", "add", ".")
    g("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x")
    g("tag", tag)
    return repo


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.manif = self.tmp / "manifesto"
        self.manif.mkdir()
        (self.manif / "provas.json").write_text(json.dumps([{"id": "PRF-1", "mechanism": {}}]), encoding="utf-8")


class Denominador(Base):
    """O denominador do teto e len(posicoes) do registro, nunca uma constante."""

    def teto(self, n):
        repo = protocolo_falso(self.tmp / f"p{n}", posicoes=n)
        return ge.gerar(repo, raiz=self.manif)["protocolo"]["main"]["teto"]

    def test_o_denominador_acompanha_o_registro(self):
        self.assertEqual(self.teto(5)["posicoes"], 5)
        self.assertEqual(self.teto(6)["posicoes"], 6)

    def test_mutacao_denominador_constante_e_pega(self):
        real = ge.particao
        with mock.patch.object(ge, "particao", lambda ev: {**real(ev), "posicoes": 5}):
            self.assertNotEqual(self.teto(6)["posicoes"], 6, "a sabotagem nao mudou nada: o teste nao mede")

    def test_particao_fecha(self):
        repo = protocolo_falso(self.tmp / "p", posicoes=5)
        p = ge.gerar(repo, raiz=self.manif)["protocolo"]["main"]["particao"]
        self.assertEqual((p["posicoes"], p["antecedentes"], p["fora_da_cadeia"], p["total"]), (5, 1, 1, 7))


class NaoEditar(Base):
    """Aceite do Bloco A: alterar um valor a mao e a conferencia reprovar."""

    def setUp(self):
        super().setUp()
        self.repo = protocolo_falso(self.tmp / "p", posicoes=5)
        self.saida = self.manif / "estado.json"
        self.saida.write_text(ge.serializar(ge.gerar(self.repo, raiz=self.manif)), encoding="utf-8")

    def conferir(self):
        with mock.patch.object(ge, "RAIZ", self.manif):
            return ge.main(["--protocolo", str(self.repo), "--saida", str(self.saida), "--conferir"])

    def test_gerado_confere(self):
        self.assertEqual(self.conferir(), 0)

    def test_valor_editado_a_mao_reprova(self):
        d = json.loads(self.saida.read_text(encoding="utf-8"))
        d["protocolo"]["main"]["teto"]["implementados_nas_posicoes"] = 5
        self.saida.write_text(ge.serializar(d), encoding="utf-8")
        self.assertEqual(self.conferir(), 1)

    def test_gerar_duas_vezes_da_o_mesmo_arquivo(self):
        # sem isto a conferencia reprovaria tudo, e reprovacao que sempre dispara nao mede
        self.assertEqual(ge.serializar(ge.gerar(self.repo, raiz=self.manif)),
                         ge.serializar(ge.gerar(self.repo, raiz=self.manif)))

    def test_traz_o_cabecalho_nao_editar(self):
        self.assertIn("NAO EDITAR", json.loads(self.saida.read_text(encoding="utf-8"))["_NAO_EDITAR"])


class Verificador(Base):
    """R06 do lado do gerador: N de M separado de K."""

    def test_n_m_e_k_separados(self):
        repo = protocolo_falso(self.tmp / "p", posicoes=5)
        v = ge.gerar(repo, raiz=self.manif)["protocolo"]["main"]["verificador"]
        self.assertEqual((v["propriedades_sustentadas"], v["verificadas"], v["detectores_disparados"]), (2, 3, 1))


if __name__ == "__main__":
    unittest.main()
