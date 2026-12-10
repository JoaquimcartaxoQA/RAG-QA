# Evidências de testes e evals

Registro das validações executadas sobre esta estrutura RAG. Os testes
automatizados usam provedor simulado, sem rede e sem custo; a execução real
com Gemini e os evals foram feitos sobre o documento fictício de laboratório
`Gateway-de-Seguros-v3-laboratorio.pdf` (11 páginas, 44 trechos).

## Testes automatizados — 14/14

Comando:

```bash
python -m pip install -r requirements.txt
python -m unittest -v
```

Reexecutado em 2026-12-10 sobre os arquivos deste repositório, incluindo o
gabarito `Gateway-v3-gabarito-RAG.csv` (24 casos), necessário ao teste que
garante que o gabarito não é enviado ao provedor:

```text
test_indexar_e_gerar_com_citacao_validada (test_mcp_rag_qa.MCPTest) ... ok
test_protocolo_tools_list_e_call (test_mcp_rag_qa.MCPTest) ... ok
test_sem_chave_erro_claro (test_mcp_rag_qa.MCPTest) ... ok
test_abstencao (test_rag_qa.RAGTest) ... ok
test_busca_e_citacao (test_rag_qa.RAGTest) ... ok
test_contrato_cliente_sem_rede (test_rag_qa.RAGTest) ... ok
test_exige_autorizacao (test_rag_qa.RAGTest) ... ok
test_gabarito_nao_vai_ao_provedor (test_rag_qa.RAGTest) ... ok
test_isolamento_assinatura (test_rag_qa.RAGTest) ... ok
test_lote_falho_nao_grava (test_rag_qa.RAGTest) ... ok
test_pdf_real (test_rag_qa.RAGTest) ... ok
test_persistencia_em_nova_instancia (test_rag_qa.RAGTest) ... ok
test_rejeita_citacao_falsa (test_rag_qa.RAGTest) ... ok
test_trecho_longo (test_rag_qa.RAGTest) ... ok

Ran 14 tests in 0.386s

OK
```

Cobertura dos testes: leitura do PDF real, trecho longo, exigência de
autorização de envio, persistência do índice em nova instância, isolamento
por assinatura do documento, busca com citação literal, rejeição de citação
falsa, abstenção sem base, lote falho sem gravação parcial, gabarito fora do
provedor, contrato do cliente sem rede e fluxo MCP de indexar/gerar com
citação validada.


O workflow `.github/workflows/testes.yml` roda esta suíte no GitHub
Actions a cada push e pull request; a primeira execução, em 2026-12-10,
concluiu com sucesso.

## Execução real com Gemini — 2026-12-09

Primeiro uso real, com autorização explícita de envio do PDF fictício:

- Índice criado: 11 páginas, 44 trechos.
- Pedido: cenários de reenvio de aviso após HTTP 503 da seguradora,
  incluindo limites de tentativas.
- Resultado: status **fundamentado**, 3 cenários com citações literais
  validadas e resolvidas para página/seção pelo código.
- Lacuna declarada: o documento não informa o tempo de espera entre o
  primeiro envio e o reenvio — o sistema declarou a ausência em vez de
  inventar um valor.

## Evals — 5/5 nos primeiros casos

`avaliar.py` mede a recuperação contra o gabarito de 24 casos
(`Gateway-v3-gabarito-RAG.csv`), mantido fora da geração:

- **Hit**: alguma seção esperada apareceu entre os trechos recuperados.
- **Cobertura**: fração das seções esperadas recuperada.

Na execução real de 2026-12-09, os 5 primeiros casos (E01–E05) tiveram
**hit em 5 de 5, com cobertura total** das seções esperadas. Os 24 casos
completos ainda não foram executados; o gabarito funciona como regressão ao
mudar chunking, busca ou modelo.

## Limites desta evidência

- Os testes automatizados provam o mecanismo (busca obrigatória, citação
  literal validada, abstenção declarada), não a qualidade semântica de
  qualquer PDF futuro.
- A validação real cobre um documento fictício de laboratório e 5 dos 24
  casos de eval.
- Citação validada garante evidência literal rastreável; não substitui a
  revisão do QA nem promete "zero alucinação".
