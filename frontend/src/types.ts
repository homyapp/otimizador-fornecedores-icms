// Espelho TypeScript dos schemas Pydantic do backend (backend/app/schemas.py)

export interface Fornecedor {
  id: number
  nome: string
  estado: string
  regime: 'normal' | 'simples'
  importado: boolean
  capacidade_total: number
}

export interface Insumo {
  id: number
  nome: string
  demanda: number
}

export interface Oferta {
  fornecedor_id: number
  preco_unit: number
  frete_unit: number
  tem_st: boolean
  mva: number
}

export interface Cenario {
  estado_destino: string
  aliquota_interna: number
  insumos: Insumo[]
  fornecedores: Fornecedor[]
  ofertas_por_insumo: Oferta[][]
  orcamento: number | null
  min_fornecedores: number
}

export interface ParamsGerador {
  n_insumos: number
  n_fornecedores: number
  seed: number
  estado_destino: string
  usar_orcamento: boolean
  min_fornecedores: number
}

export interface ParamsGA {
  tamanho_populacao: number
  max_geracoes: number
  taxa_mutacao: number | null // null = regra 1/N
  taxa_crossover: number
  tipo_crossover: 'uniforme' | 'um_ponto'
  n_elite: number
  k_torneio: number
  taxa_imigrantes: number // fração da população trocada por aleatórios/geração
  paciencia_estagnacao: number
  seed: number | null
}

export interface DetalheEscolha {
  insumo: string
  demanda: number
  fornecedor: string
  estado: string
  aliquota_icms: number
  custo_produto: number
  custo_frete: number
  custo_st: number
  credito_icms: number
  custo_efetivo: number
}

export interface Violacoes {
  excesso_capacidade: number
  excesso_orcamento: number
  fornecedores_faltantes: number
}

export interface Solucao {
  genes: number[]
  custo_efetivo: number
  custo_penalizado: number
  viavel: boolean
  violacoes: Violacoes
  detalhes: DetalheEscolha[]
}

export interface GeracaoInfo {
  geracao: number
  melhor_custo: number
  custo_medio: number
}

export interface ResultadoGA {
  solucao: Solucao
  historico: GeracaoInfo[]
  geracoes_executadas: number
  avaliacoes: number
  tempo_ms: number
  parou_por: 'max_geracoes' | 'estagnacao'
}

export interface ResultadoBaseline {
  metodo: 'guloso' | 'aleatorio' | 'forca_bruta'
  solucao: Solucao | null
  avaliacoes: number
  tempo_ms: number
  observacao: string
}

export interface RespostaOtimizar {
  ga: ResultadoGA
  baselines: ResultadoBaseline[]
  tamanho_espaco_busca: number
}
