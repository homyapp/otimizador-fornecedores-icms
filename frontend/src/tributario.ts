// Espelho (apenas para EXIBIÇÃO do dataset) das regras de backend/app/custo.py.
// A otimização usa sempre o cálculo do backend; se as regras mudarem lá,
// atualizar aqui também.

import type { Cenario, Fornecedor, Oferta } from './types'

const SUL_SUDESTE = new Set(['SP', 'RJ', 'MG', 'PR', 'SC', 'RS'])
const NORTE_NE_CO_ES = new Set([
  'AC', 'AP', 'AM', 'PA', 'RO', 'RR', 'TO',
  'AL', 'BA', 'CE', 'MA', 'PB', 'PE', 'PI', 'RN', 'SE',
  'DF', 'GO', 'MT', 'MS',
  'ES',
])

export function aliquotaICMS(
  origem: string, destino: string, importado: boolean, interna: number,
): number {
  if (origem === destino) return interna
  if (importado) return 0.04
  if (SUL_SUDESTE.has(origem) && NORTE_NE_CO_ES.has(destino)) return 0.07
  return 0.12
}

export interface CustoUnitario {
  aliquota: number
  stUnit: number
  creditoUnit: number
  efetivoUnit: number
}

/** Custo efetivo por unidade de uma oferta (preço + frete + ST − crédito). */
export function custoUnitario(
  oferta: Oferta, fornecedor: Fornecedor, cenario: Cenario,
): CustoUnitario {
  const aliquota = aliquotaICMS(
    fornecedor.estado, cenario.estado_destino, fornecedor.importado, cenario.aliquota_interna)
  const icmsDestacado = aliquota * oferta.preco_unit

  let stUnit = 0
  let creditoUnit = 0
  if (oferta.tem_st) {
    stUnit = Math.max(0, oferta.preco_unit * (1 + oferta.mva) * cenario.aliquota_interna - icmsDestacado)
  } else if (fornecedor.regime !== 'simples') {
    creditoUnit = icmsDestacado
  }

  return {
    aliquota,
    stUnit,
    creditoUnit,
    efetivoUnit: oferta.preco_unit + oferta.frete_unit + stUnit - creditoUnit,
  }
}
