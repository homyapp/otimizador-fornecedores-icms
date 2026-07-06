import type { Cenario, ParamsGA, ParamsGerador, RespostaOtimizar } from './types'

async function post<T>(url: string, body: unknown): Promise<T> {
  const resp = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!resp.ok) {
    throw new Error(`Erro ${resp.status}: ${await resp.text()}`)
  }
  return resp.json()
}

export const gerarCenario = (params: ParamsGerador) =>
  post<Cenario>('/api/cenario', params)

export const otimizar = (cenario: Cenario, params: ParamsGA) =>
  post<RespostaOtimizar>('/api/otimizar', { cenario, params, rodar_baselines: true })
