import io, json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

import mcp_rag_qa
from rag_qa import Indice
from test_rag_qa import PDF, Simulado


class MCPTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.indice = Indice(Path(self.tmp.name) / "indice.sqlite3")
        self.fake = Simulado()

    def test_indexar_e_gerar_com_citacao_validada(self):
        r = mcp_rag_qa.indexar_documento(str(PDF), True, indice=self.indice, gemini=self.fake)
        self.assertEqual((r["estado"], r["paginas"], r["trechos"]), ("criado", 11, 44))
        r2 = mcp_rag_qa.indexar_documento(str(PDF), False, indice=self.indice, gemini=self.fake)
        self.assertEqual(r2["estado"], "reutilizado")
        saida = mcp_rag_qa.gerar_cenarios(
            str(PDF), "Quantas tentativas apos HTTP 503?", indice=self.indice, gemini=self.fake
        )
        self.assertEqual(saida["resultado"]["status"], "fundamentado")
        evidencia = saida["resultado"]["itens"][0]["evidencia"][0]
        self.assertTrue(evidencia["pagina"] > 0 and evidencia["secao"])

    def test_sem_chave_erro_claro(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError):
                mcp_rag_qa._gemini()

    def test_protocolo_tools_list_e_call(self):
        pedidos = "\n".join([
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
            json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                        "params": {"name": "inexistente", "arguments": {}}}),
        ]) + "\n"
        saida = io.StringIO()
        with patch("sys.stdout", saida):
            mcp_rag_qa.servir(io.StringIO(pedidos))
        respostas = [json.loads(l) for l in saida.getvalue().splitlines()]
        self.assertEqual([r["id"] for r in respostas], [1, 2, 3])
        nomes = [t["name"] for t in respostas[1]["result"]["tools"]]
        self.assertEqual(nomes, ["indexar_documento", "buscar_documentacao", "gerar_cenarios"])
        self.assertIn("error", respostas[2])


if __name__ == "__main__":
    unittest.main()
