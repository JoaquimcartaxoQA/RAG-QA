import tempfile, unittest, sqlite3
from dataclasses import replace
from pathlib import Path
from rag_qa import DIM, Trecho, Indice, Gemini, executar, ler_pdf, validar, segmentos, CHUNK_SIZE
from avaliar import avaliar

ROOT=Path(__file__).resolve().parent
PDF=ROOT/'Gateway-de-Seguros-v3-laboratorio.pdf'
CSV=ROOT/'Gateway-v3-gabarito-RAG.csv'
def vector(pos):
    v=[0.0]*DIM
    v[pos]=1.0
    return v

class Simulado:
    def __init__(self):
        self.lotes=0
    def documentos(self, chunks):
        self.lotes+=1
        return [vector(1 if t.secao=='7.2' else 0) for t in chunks]
    def consulta(self,p):
        return vector(1)
    def gerar(self,modo,q,fontes):
        t=fontes[0]
        return {'status':'fundamentado','lacuna':'','itens':[{
            'cenario':'Reenvio','precondicoes':'Aviso pendente','acao':'Reenviar','esperado':'Aplicar a regra',
            'tipo':'regressao','evidencia':[{'id':t.id,'citacao':t.texto[:65].strip()}]}]}

class RAGTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=ler_pdf(PDF)
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'indice.sqlite3'
        self.indice=Indice(self.path)
        self.fake=Simulado()
    def preparar(self):
        return self.indice.preparar(self.doc,self.fake,True)
    def test_pdf_real(self):
        self.assertEqual((self.doc.paginas,len(self.doc.trechos)),(11,44))
        t=next(t for t in self.doc.trechos if t.secao=='7.2')
        self.assertEqual(t.pagina,7)
        self.assertIn('reenvio',t.texto)
    def test_trecho_longo(self):
        partes=list(segmentos('palavra '*800))
        self.assertGreater(len(partes),2)
        self.assertTrue(all(len(p)<=CHUNK_SIZE for p in partes))
    def test_exige_autorizacao(self):
        with self.assertRaises(PermissionError):
            self.indice.preparar(self.doc,self.fake)
        self.assertEqual(self.fake.lotes,0)
    def test_persistencia_em_nova_instancia(self):
        self.assertEqual(self.preparar(),'criado')
        self.assertEqual(Indice(self.path).preparar(self.doc,self.fake),'reutilizado')
        self.assertEqual(self.fake.lotes,6)
    def test_isolamento_assinatura(self):
        self.preparar()
        with self.assertRaises(ValueError):
            self.indice.buscar(replace(self.doc,assinatura='outro'),self.fake,'503')
    def test_busca_e_citacao(self):
        self.preparar()
        r=executar(self.indice,self.doc,self.fake,'Quantas tentativas após HTTP 503 da seguradora?')
        self.assertIn('7.2',[p['secao'] for p in r['recuperados']])
        e=r['resultado']['itens'][0]['evidencia'][0]
        self.assertTrue(e['pagina']>0)
    def test_rejeita_citacao_falsa(self):
        t=Trecho('T1','teste.pdf',1,'2.1','Teste','Esta regra está documentada.')
        saida=self.fake.gerar('cenarios','',[t])
        saida['itens'][0]['evidencia'][0]['citacao']='Texto que nunca esteve aqui.'
        with self.assertRaises(ValueError):
            validar(saida,[t],'cenarios')
    def test_abstencao(self):
        self.assertEqual(validar({'status':'insuficiente','itens':[],'lacuna':'Sem regra no contexto.'},[],'pergunta')['itens'],[])
    def test_lote_falho_nao_grava(self):
        self.fake.documentos=lambda _: []
        with self.assertRaises(RuntimeError):
            self.preparar()
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute('select count(*) from vetores').fetchone()[0],0)
    def test_gabarito_nao_vai_ao_provedor(self):
        self.preparar()
        consultas=[]
        self.fake.consulta=lambda q:(consultas.append(q),vector(1))[1]
        r=avaliar(self.indice,self.doc,self.fake,CSV,limite=1)
        self.assertEqual(consultas,[r[0]['pergunta']])
        self.assertTrue(r[0]['gabarito_local'])
    def test_contrato_cliente_sem_rede(self):
        class Cliente(Gemini):
            def _post(self, model, endpoint, payload):
                chamadas.append((model,endpoint,payload))
                if endpoint=='batchEmbedContents': return {'embeddings':[{'values':vector(1)}]}
                if endpoint=='embedContent': return {'embedding':{'values':vector(1)}}
                return {'candidates':[{'finishReason':'STOP','content':{'parts':[{'text':'{"status":"insuficiente","itens":[],"lacuna":"sem fonte"}'}]}}]}
        chamadas=[]
        c=Cliente('teste-nao-real')
        c.documentos(self.doc.trechos[:1]); c.consulta('pergunta'); c.gerar('pergunta','pergunta',[])
        self.assertEqual([x[1] for x in chamadas],['batchEmbedContents','embedContent','generateContent'])
        self.assertEqual(chamadas[2][2]['generationConfig']['responseMimeType'],'application/json')

if __name__=='__main__':
    unittest.main()
