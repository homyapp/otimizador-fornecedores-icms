# Otimizador de Planejamento Tributário — Algoritmo Genético

Projeto final de **Sistemas Inteligentes Aplicados** (UTFPR).

Uma empresa (Lucro Real/Presumido) precisa comprar N insumos, cada um disponível
em vários fornecedores de estados diferentes. A escolha do fornecedor muda o
preço, o frete, a alíquota interestadual de ICMS (7% / 12% / 4% importado) e,
portanto, o **crédito de ICMS aproveitável**, além da incidência de **ICMS-ST**.
O objetivo é escolher 1 fornecedor por insumo minimizando o **custo efetivo**:

```
custo_efetivo = Σ (preço + frete + ICMS-ST não-creditável) − crédito_ICMS

sujeito a:  capacidade dos fornecedores (compartilhada entre insumos)
            orçamento de compra (gasto bruto)
            nº mínimo de fornecedores distintos
```

É um problema de atribuição combinatória (`fornecedores^insumos` combinações) —
com 20 insumos × 12 fornecedores o espaço passa de 10¹⁹, inviável por força
bruta. É onde a metaheurística ganha.

## Como rodar

```bash
# Backend (FastAPI) — http://localhost:8000  (docs em /docs)
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --port 8000

# Frontend (Vue 3 + TS) — http://localhost:5173
cd frontend
npm install
npm run dev

# Testes e experimentos de validação
cd backend
.venv/bin/python -m pytest tests/ -v
.venv/bin/python experimentos.py

# Apresentação (slides HTML autocontidos — abrir no navegador)
xdg-open apresentacao/index.html   # ← → navegam · N notas do apresentador · F tela cheia
```

## Arquitetura

```
backend/app/
  schemas.py    # modelos Pydantic (cenário, parâmetros, resultados)
  gerador.py    # gerador de cenários simulados (parametrizável, com seed)
  custo.py      # modelo de custo efetivo + regras de ICMS + penalidades
  ga.py         # o Algoritmo Genético, escrito à mão
  baselines.py  # força bruta, guloso, busca aleatória
  main.py       # API FastAPI (POST /api/cenario, POST /api/otimizar)
frontend/src/
  App.vue                            # formulários + abas Cenário/Resultados
  tributario.ts                      # espelho das regras de ICMS (só p/ exibição)
  components/VisaoCenario.vue        # dataset: fornecedores + matriz de ofertas
  components/GraficoConvergencia.vue # curva de convergência (Chart.js)
  components/CartoesComparacao.vue   # AG vs guloso vs aleatório vs força bruta
  components/TabelaEscolhas.vue      # decomposição do custo por insumo
```

## Design do AG

| Elemento   | Implementação |
|------------|---------------|
| Cromossomo | vetor de inteiros de tamanho N; gene *i* = índice da oferta escolhida p/ o insumo *i* |
| Fitness    | −custo_penalizado; violações viram penalidade **proporcional** (não binária), p/ o AG "descer a rampa" até a viabilidade |
| Seleção    | torneio (k=3) + elitismo (2 melhores passam intactos) |
| Crossover  | uniforme (padrão) ou 1 ponto, taxa 0,9 |
| Mutação    | troca a oferta de um gene; taxa padrão **1/N por gene** (regra de bolso) |
| Imigrantes | 10% da população trocada por indivíduos aleatórios a cada geração ("random immigrants" — diversidade contínua) |
| Parada     | nº máx. de gerações OU estagnação (paciência de gerações sem melhora) |

## Modelo tributário (simplificações didáticas)

- Alíquota da operação: mesma UF → interna (18%); importado → 4%;
  origem S/SE (exceto ES) → destino N/NE/CO+ES → 7%; demais → 12%.
- Crédito de ICMS = alíquota × preço (ICMS "por dentro" destacado na nota).
  Fornecedor do Simples Nacional → sem crédito. Operação com ST → sem crédito.
- ICMS-ST = preço × (1+MVA) × alíquota interna − ICMS destacado (não recuperável).
- Preços já embutem ICMS; PIS/COFINS/IPI ficam fora do escopo do MVP.

## Validação (resultados)

1. **Instância pequena** (6×4, força bruta viável): AG encontra o **ótimo global
   em 10/10 seeds** com parâmetros padrão.
2. **Instância grande** (20×12, espaço ≈ 1,3×10¹⁹): AG entrega solução **viável**;
   o guloso estoura a capacidade dos fornecedores baratos (inviável, +314% com
   penalidade) e a busca aleatória com o MESMO nº de avaliações fica ~7% pior.
3. **Curva de convergência** do melhor custo é monotônica (garantida pelo
   elitismo); o custo médio da população oscila por causa dos imigrantes
   aleatórios — os dois aparecem por geração na interface.

Lições de ajuste que valem slide: (a) mutação 0,05 fixa deixava gap de até 4%
em cromossomos curtos — a regra 1/N zerou; (b) estagnação vem de perda de
diversidade: aumentar a paciência não resolve, aumentar população ou injetar
imigrantes sim.

## Gerador de cenários: garantia de viabilidade

Como cada insumo é atendido por um único fornecedor, sortear capacidades
livremente pode criar instâncias **impossíveis** (com muitos fornecedores a
capacidade era fatiada em pedaços menores que a demanda dos insumos grandes).
O gerador evita isso com três pisos de capacidade: (a) uma base agregada
apertada (~1,4× a demanda total), (b) uma **solução viável plantada** — uma
atribuição sorteada e escondida cujo custo o orçamento também respeita — e
(c) a regra de "oferta honesta": todo fornecedor consegue entregar sozinho o
maior insumo que oferta. A instância continua difícil (capacidade ≪ soma das
demandas ofertadas), mas o conjunto viável nunca é vazio.

## Por que o guloso falha (o ponto da demo)

O guloso escolhe, insumo a insumo, a oferta de menor custo efetivo isolado —
e concentra as compras nos fornecedores baratos, estourando a **capacidade
compartilhada** entre insumos. O "mais barato no papel" é infactível na prática.
O AG enxerga o problema inteiro de uma vez e negocia esses acoplamentos.
