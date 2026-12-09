# RAG QA — ferramenta do Senior QA Engineering Mentor

Interface MCP (stdio) sobre `rag_qa.py`: `indexar_documento`,
`buscar_documentacao` e `gerar_cenarios`, para cenários de teste fundamentados
em PDF de documentação/regra de negócio, com citação literal validada e
abstenção declarada. Skill correspondente:
`skills/rag-cenarios-documentacao/`.

```powershell
python -m pip install -r requirements.txt
python -m unittest -v
$env:GEMINI_API_KEY = "..."   # somente no ambiente, nunca no codigo
python mcp_rag_qa.py          # servidor MCP stdio
```

A primeira indexação de um PDF exige autorização explícita do usuário
(embeddings via Gemini). Índice local versionado pela assinatura do PDF.
