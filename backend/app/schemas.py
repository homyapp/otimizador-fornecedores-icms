"""Modelos de dados (Pydantic) do otimizador de planejamento tributário.

Modelagem do problema:
  - A empresa (compradora, regime não-cumulativo: Lucro Real/Presumido)
    precisa comprar N insumos, cada um com uma demanda em unidades.
  - Existem M fornecedores, cada um em um estado, com uma CAPACIDADE TOTAL
    de unidades (compartilhada entre todos os insumos que ele fornece).
  - Cada par (insumo, fornecedor) que existe no mercado é uma OFERTA, com
    preço unitário, frete unitário e indicação de ICMS-ST.
  - Solução: escolher exatamente 1 oferta (fornecedor) por insumo.
"""

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Cenário (entrada)
# ---------------------------------------------------------------------------

class Fornecedor(BaseModel):
    id: int
    nome: str
    estado: str                      # UF de origem, ex.: "SP"
    regime: str = "normal"           # "normal" (destaca ICMS) ou "simples" (sem crédito)
    importado: bool = False          # produto de origem importada (alíquota 4%)
    capacidade_total: float          # unidades que consegue entregar no período (todos os insumos)


class Insumo(BaseModel):
    id: int
    nome: str
    demanda: float                   # unidades necessárias


class Oferta(BaseModel):
    fornecedor_id: int
    preco_unit: float                # preço com ICMS embutido (preço "de nota")
    frete_unit: float
    tem_st: bool = False             # incide ICMS-ST nesta operação?
    mva: float = 0.0                 # margem de valor agregado usada no cálculo do ST


class Cenario(BaseModel):
    estado_destino: str = "PR"       # UF da empresa compradora
    aliquota_interna: float = 0.18   # alíquota interna do estado de destino
    insumos: list[Insumo]
    fornecedores: list[Fornecedor]
    # ofertas_por_insumo[i] = lista de ofertas disponíveis para o insumo i
    ofertas_por_insumo: list[list[Oferta]]
    orcamento: float | None = None   # teto de gasto bruto (preço + frete); None = sem limite
    min_fornecedores: int = 1        # nº mínimo de fornecedores distintos (mitigação de risco)


class ParamsGerador(BaseModel):
    n_insumos: int = Field(8, ge=1, le=50)
    n_fornecedores: int = Field(6, ge=2, le=30)
    seed: int = 42
    estado_destino: str = "PR"
    usar_orcamento: bool = True
    min_fornecedores: int = Field(2, ge=1)


# ---------------------------------------------------------------------------
# Parâmetros do AG
# ---------------------------------------------------------------------------

class ParamsGA(BaseModel):
    tamanho_populacao: int = Field(80, ge=10, le=1000)
    max_geracoes: int = Field(150, ge=1, le=2000)
    # probabilidade de mutação por gene; None = regra de bolso 1/N (N = nº de genes)
    taxa_mutacao: float | None = Field(None, ge=0.0, le=1.0)
    taxa_crossover: float = Field(0.9, ge=0.0, le=1.0)
    tipo_crossover: str = "uniforme"                    # "uniforme" ou "um_ponto"
    n_elite: int = Field(2, ge=0, le=50)
    k_torneio: int = Field(3, ge=2, le=10)
    # fração da população substituída por indivíduos aleatórios a cada geração
    # ("random immigrants") — mantém diversidade e evita convergência prematura
    taxa_imigrantes: float = Field(0.10, ge=0.0, le=0.5)
    paciencia_estagnacao: int = Field(30, ge=1)         # gerações sem melhora p/ parar
    seed: int | None = 42


# ---------------------------------------------------------------------------
# Resultados (saída)
# ---------------------------------------------------------------------------

class DetalheEscolha(BaseModel):
    """Decomposição do custo de um insumo para a oferta escolhida."""
    insumo: str
    demanda: float
    fornecedor: str
    estado: str
    aliquota_icms: float
    custo_produto: float
    custo_frete: float
    custo_st: float
    credito_icms: float
    custo_efetivo: float


class Violacoes(BaseModel):
    excesso_capacidade: float = 0.0   # unidades acima da capacidade, somadas
    excesso_orcamento: float = 0.0    # R$ acima do orçamento
    fornecedores_faltantes: int = 0   # quantos faltam p/ atingir o mínimo


class Solucao(BaseModel):
    genes: list[int]                  # gene i = índice da oferta escolhida p/ insumo i
    custo_efetivo: float              # custo real (sem penalidade)
    custo_penalizado: float           # custo + penalidades (o que o AG otimiza)
    viavel: bool
    violacoes: Violacoes
    detalhes: list[DetalheEscolha]


class GeracaoInfo(BaseModel):
    geracao: int
    melhor_custo: float               # custo penalizado do melhor indivíduo
    custo_medio: float


class ResultadoGA(BaseModel):
    solucao: Solucao
    historico: list[GeracaoInfo]
    geracoes_executadas: int
    avaliacoes: int                   # nº total de avaliações de fitness
    tempo_ms: float
    parou_por: str                    # "max_geracoes" ou "estagnacao"


class ResultadoBaseline(BaseModel):
    metodo: str                       # "guloso", "aleatorio", "forca_bruta"
    solucao: Solucao | None
    avaliacoes: int
    tempo_ms: float
    observacao: str = ""


class RequisicaoOtimizar(BaseModel):
    cenario: Cenario
    params: ParamsGA = ParamsGA()
    rodar_baselines: bool = True


class RespostaOtimizar(BaseModel):
    ga: ResultadoGA
    baselines: list[ResultadoBaseline]
    tamanho_espaco_busca: float       # nº de combinações possíveis (float p/ nºs gigantes)
