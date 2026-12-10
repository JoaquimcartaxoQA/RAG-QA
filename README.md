# RAG-QA — Cenários de teste fundamentados em documentação

Estrutura RAG (Retrieval-Augmented Generation) para QA: a partir de um PDF de
documentação ou regra de negócio, gera cenários de teste **somente com
evidência literal do documento**, com página e seção resolvidas por código —
e declara a lacuna quando o documento não sustenta a resposta, em vez de
inventar.

É a ferramenta da skill `rag-cenarios-documentacao` do plugin
**Senior QA Engineering Mentor**.

## O problema

Um modelo de linguagem gerando cenários "de memória" produz testes
plausíveis, mas sem rastreabilidade: ninguém sabe de qual regra cada cenário
nasceu, e regras inventadas viram defeitos falsos ou cobertura falsa.

Esta estrutura inverte isso:

- **Recuperação obrigatória antes da geração** — o modelo só enxerga os
  trechos recuperados do documento, nunca o conhecimento externo.
- **Citação literal validada por código** — cada cenário carrega uma citação
  que precisa existir, palavra por palavra, no trecho recuperado. Citação
  que não confere é rejeitada.
- **Página e seção resolvidas por código**, não pelo modelo.
- **Abstenção declarada** — sem evidência suficiente, o retorno é
  `insuficiente` com a lacuna explícita, para o QA decidir o próximo passo.
- **Revisão humana por último** — a estrutura propõe com evidência; quem
  aprova o cenário é o profissional de QA.

## Como funciona

1. `ler_pdf` extrai o texto e divide em trechos por subseções numeradas,
   preservando página e seção de cada trecho.
2. Os embeddings (Gemini) são persistidos em SQLite local, versionados pela
   assinatura do PDF: documento alterado gera índice novo, sem mistura.
3. A busca é híbrida: similaridade de cosseno + BM25 sobre os trechos.
4. O modelo recebe apenas a pergunta e os trechos recuperados e gera os
   cenários com citações literais.
5. O código valida cada citação contra os trechos, resolve página/seção e
   rejeita o que não tiver evidência.

## Interface MCP

`mcp_rag_qa.py` é um servidor MCP (stdio) com três ferramentas:

- `indexar_documento(pdf, autorizar_envio)` — indexa o PDF. A primeira
  indexação exige autorização explícita, porque os trechos são enviados ao
  Gemini para gerar os embeddings.
- `buscar_documentacao(pdf, consulta, k=7)` — retorna os trechos mais
  relevantes, com página e seção.
- `gerar_cenarios(pdf, pedido, k=7)` — gera cenários fundamentados ou
  declara a lacuna.

## Documento de laboratório

`Gateway-de-Seguros-v3-laboratorio.pdf` é uma documentação fictícia de um
gateway de seguros, com 11 páginas e 44 seções, criada para validar a
estrutura: regras de negócio, contratos de API, estados, erros e critérios
de aceite em um único documento rastreável.

## Evals: qualidade medida, não presumida

RAG sem avaliação é promessa. `avaliar.py` mede a recuperação contra um
conjunto de 24 casos de avaliação mantido **fora** da geração:

- **Hit**: alguma seção esperada apareceu entre os trechos recuperados?
- **Cobertura**: que fração das seções esperadas foi recuperada?

Na primeira execução real com o documento de laboratório, os 5 primeiros
casos tiveram hit em 5 de 5, com cobertura total das seções esperadas. O
conjunto de avaliação funciona como regressão: mudou chunking, busca ou
modelo, roda-se o eval antes de confiar no resultado.

Resultados, comandos e limites das validações estão registrados em
[`EVIDENCIAS.md`](EVIDENCIAS.md); a suíte de 14 testes roda no GitHub a
cada push pelo workflow `.github/workflows/testes.yml`.

## Uso

```bash
python -m pip install -r requirements.txt
python -m unittest -v            # testes locais, sem rede
export GEMINI_API_KEY="..."      # somente no ambiente, nunca no código
python mcp_rag_qa.py             # servidor MCP stdio
```

No PowerShell:

```powershell
python -m pip install -r requirements.txt
python -m unittest -v
$env:GEMINI_API_KEY = "..."      # somente no ambiente, nunca no código
python mcp_rag_qa.py
```

## Limites assumidos

- Sem OCR: PDFs escaneados precisam de texto extraível.
- Busca exata em SQLite, adequada a documentos de laboratório e regras de
  negócio; não é um serviço vetorial distribuído.
- A validação de citação garante evidência literal rastreável e abstenção
  declarada — não substitui a revisão do QA nem promete "zero alucinação".

## Autor

Joaquim Cartaxo — Senior QA Engineer, qualidade de software aplicada a IA e
engenharia de agentes.
