"""Compara recuperação com gabarito local; opcionalmente coleta respostas para revisão humana."""
from csv import DictReader
from pathlib import Path
from rag_qa import validar

def avaliar(indice, doc, gemini, gabarito, *, gerar=False, limite=5, k=7):
    if not 1 <= limite <= 24:
        raise ValueError('Escolha de 1 a 24 casos. Comece com poucos.')
    with Path(gabarito).open(encoding='utf-8-sig',newline='') as f:
        casos=list(DictReader(f,delimiter=';'))[:limite]
    linhas=[]
    for caso in casos:
        q=caso['pergunta']
        fontes=indice.buscar(doc,gemini,q,k)
        esperadas={x.strip() for x in caso['paginas_e_secoes_esperadas'].split('|')[1].split(',')}
        encontradas={t.secao for t in fontes}
        linha={'id':caso['id'],'pergunta':q,'hit':bool(esperadas & encontradas),
               'cobertura':len(esperadas & encontradas)/len(esperadas),
               'esperadas':sorted(esperadas),'recuperadas':list(dict.fromkeys(t.secao for t in fontes)),
               'gabarito_local':caso['resposta_esperada']}
        if gerar:
            try:
                linha['resposta']=validar(gemini.gerar('pergunta',q,fontes),fontes,'pergunta')
            except ValueError as e:
                linha['resposta_rejeitada']=str(e)
        linhas.append(linha)
    return linhas
