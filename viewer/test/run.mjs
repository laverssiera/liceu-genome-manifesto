// node viewer/test/run.mjs — a CI roda isto; sai 1 se alguma mutacao nao for pega.
import { executar } from "./mutacoes.mjs";
const { ok, linhas } = executar();
console.log(linhas.join("\n"));
console.log(ok ? "\nTODAS AS MUTACOES PEGAS" : "\nMUTACAO NAO PEGA");
process.exit(ok ? 0 : 1);
