"""Interface fina MCP (stdio) sobre rag_qa.py para o Senior QA Engineering Mentor.

Ferramentas:
- indexar_documento(pdf, autorizar_envio): indexa o PDF com assinatura versionada.
- gerar_cenarios(pdf, pedido, k): busca hibrida + geracao + validacao de citacoes.
- buscar_documentacao(pdf, consulta, k): apenas recuperacao, com pagina/secao.

A chave do Gemini vem da variavel de ambiente GEMINI_API_KEY (nunca do codigo).
Sem a chave, as ferramentas retornam erro claro; nada e gerado sem base.
"""
from __future__ import annotations
import json, os, sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rag_qa import Gemini, Indice, executar, ler_pdf  # noqa: E402

BASE = Path(__file__).resolve().parent
INDICE_PADRAO = BASE / "indice_rag_qa.sqlite3"


def _gemini():
    chave = os.environ.get("GEMINI_API_KEY", "").strip()
    if not chave:
        raise RuntimeError(
            "GEMINI_API_KEY nao configurada. Defina a variavel de ambiente "
            "antes de indexar ou gerar cenarios; sem ela nada e enviado ao Gemini."
        )
    return Gemini(chave)


def indexar_documento(pdf: str, autorizar_envio: bool = False, indice=None, gemini=None) -> dict:
    doc = ler_pdf(pdf)
    idx = indice or Indice(str(INDICE_PADRAO))
    estado = idx.preparar(doc, gemini or _gemini(), autorizar_envio=autorizar_envio)
    return {
        "estado": estado,
        "assinatura": doc.assinatura,
        "paginas": doc.paginas,
        "trechos": len(doc.trechos),
        "arquivo": Path(pdf).name,
    }


def buscar_documentacao(pdf: str, consulta: str, k: int = 7, indice=None, gemini=None) -> dict:
    doc = ler_pdf(pdf)
    idx = indice or Indice(str(INDICE_PADRAO))
    fontes = idx.buscar(doc, gemini or _gemini(), consulta, k)
    return {"assinatura": doc.assinatura, "trechos": [asdict(t) for t in fontes]}


def gerar_cenarios(pdf: str, pedido: str, k: int = 7, indice=None, gemini=None) -> dict:
    doc = ler_pdf(pdf)
    idx = indice or Indice(str(INDICE_PADRAO))
    saida = executar(idx, doc, gemini or _gemini(), pedido, modo="cenarios", k=k)
    saida["assinatura"] = doc.assinatura
    return saida


FERRAMENTAS = {
    "indexar_documento": {
        "description": "Indexa um PDF de documentacao/regra de negocio no RAG local, com assinatura versionada. Requer autorizar_envio=true na primeira indexacao (embeddings via Gemini).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "pdf": {"type": "string", "description": "Caminho do PDF textual (ate 25 MB, 1-150 paginas)."},
                "autorizar_envio": {"type": "boolean", "default": False},
            },
            "required": ["pdf"],
        },
        "fn": lambda a: indexar_documento(a["pdf"], bool(a.get("autorizar_envio", False))),
    },
    "buscar_documentacao": {
        "description": "Recupera trechos relevantes do PDF indexado (busca hibrida), com pagina, secao e texto literal.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "pdf": {"type": "string"},
                "consulta": {"type": "string"},
                "k": {"type": "integer", "default": 7, "minimum": 1, "maximum": 12},
            },
            "required": ["pdf", "consulta"],
        },
        "fn": lambda a: buscar_documentacao(a["pdf"], a["consulta"], int(a.get("k", 7))),
    },
    "gerar_cenarios": {
        "description": "Gera cenarios de teste fundamentados no PDF: busca obrigatoria, citacao literal validada por cenario e abstencao declarada quando nao ha base nos trechos recuperados.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "pdf": {"type": "string"},
                "pedido": {"type": "string"},
                "k": {"type": "integer", "default": 7, "minimum": 1, "maximum": 12},
            },
            "required": ["pdf", "pedido"],
        },
        "fn": lambda a: gerar_cenarios(a["pdf"], a["pedido"], int(a.get("k", 7))),
    },
}


def _responder(id_, resultado=None, erro=None):
    msg = {"jsonrpc": "2.0", "id": id_}
    if erro is not None:
        msg["error"] = erro
    else:
        msg["result"] = resultado
    sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def servir(entrada=None):
    for linha in (entrada or sys.stdin):
        linha = linha.strip()
        if not linha:
            continue
        try:
            req = json.loads(linha)
        except ValueError:
            continue
        metodo, id_ = req.get("method"), req.get("id")
        params = req.get("params") or {}
        if metodo == "initialize":
            _responder(id_, {
                "protocolVersion": params.get("protocolVersion", "2024-11-05"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "rag-qa-mentor", "version": "0.1.0"},
            })
        elif metodo == "notifications/initialized":
            continue
        elif metodo == "tools/list":
            _responder(id_, {"tools": [
                {"name": nome, "description": f["description"], "inputSchema": f["inputSchema"]}
                for nome, f in FERRAMENTAS.items()
            ]})
        elif metodo == "tools/call":
            nome = params.get("name")
            ferramenta = FERRAMENTAS.get(nome)
            if ferramenta is None:
                _responder(id_, erro={"code": -32602, "message": f"Ferramenta desconhecida: {nome}"})
                continue
            try:
                resultado = ferramenta["fn"](params.get("arguments") or {})
                _responder(id_, {"content": [{"type": "text", "text": json.dumps(resultado, ensure_ascii=False)}]})
            except Exception as e:  # erro da ferramenta volta como conteudo, nao derruba o servidor
                _responder(id_, {"content": [{"type": "text", "text": f"Erro: {e}"}], "isError": True})
        elif id_ is not None:
            _responder(id_, erro={"code": -32601, "message": f"Metodo nao suportado: {metodo}"})


if __name__ == "__main__":
    servir()
