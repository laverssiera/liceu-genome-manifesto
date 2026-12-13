# liceu-genome-manifesto

O que as CIs do ecossistema LICEU precisam do genoma (privado), e nada alem.

**Este repositorio e DERIVADO.** Nada aqui se edita a mao: o conteudo inteiro e
gerado por `tools/manifesto_publico.py` no liceu-genome, e a CI do genoma
confere byte a byte que este repositorio e o derivado do head dela.

| arquivo | o que e |
|---|---|
| `provas.json` | provas vigentes com superficie: id e `mechanism` (repo, paths, content_hash, commit; e reexecuted_at, attested_by quando a prova foi reexecutada) |
| `pfc.json` | falsas afirmacoes evitadas: id e os testes de regressao (repo, file, name) |
| `tools/` | as ferramentas que as CIs rodam, copias byte a byte das do genoma; entre elas a guarda de privacidade dos repositorios publicos, sem a lista de negacao, que entra por secret |

Gerado AQUI, pela CI deste repositorio, e nao pelo genoma (o genoma confere o
resto e deixa estes fora, por lista fechada):

| arquivo | o que e |
|---|---|
| `estado.json` | o estado que o visualizador mostra, DERIVADO por `scripts/gerar_estado.py` do liceu-protocol (tag publicada e main) e do `provas.json`. NAO EDITAR: a CI regenera e reprova a diferenca |
| `scripts/` | o gerador e os testes dele |
| `viewer/` | o visualizador, somente leitura; le `estado.json` por fetch relativo, sem dado embutido |
| `.github/` | a CI que regenera o estado e roda as mutacoes das regras da tela |

Sem titulo, nota ou evidencia de prova nenhuma. Os consumidores buscam tudo
POR SHA: `git ls-remote` no main, e daqui em diante a URL do sha.
