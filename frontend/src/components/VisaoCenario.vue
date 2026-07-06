<script setup lang="ts">
// Visão do dataset: tabela de fornecedores + matriz de ofertas
// (insumo × fornecedor) com o custo efetivo unitário de cada célula.
import { computed } from 'vue'
import type { Cenario, Oferta } from '../types'
import { custoUnitario } from '../tributario'

const props = defineProps<{
  cenario: Cenario
  // fornecedor_id escolhido pelo AG para cada insumo (se já otimizou)
  escolhaGA?: number[]
}>()

interface Celula {
  oferta: Oferta
  efetivoUnit: number
  aliquota: number
  stUnit: number
  creditoUnit: number
  minDaLinha: boolean   // menor custo efetivo do insumo = escolha do guloso
  escolhidaGA: boolean
}

const linhas = computed(() =>
  props.cenario.insumos.map((insumo, i) => {
    const porFornecedor = new Map<number, Celula>()
    const ofertas = props.cenario.ofertas_por_insumo[i]

    let menorCusto = Infinity
    const celulas = ofertas.map((oferta) => {
      const forn = props.cenario.fornecedores.find((f) => f.id === oferta.fornecedor_id)!
      const c = custoUnitario(oferta, forn, props.cenario)
      menorCusto = Math.min(menorCusto, c.efetivoUnit)
      return { oferta, ...c }
    })

    for (const c of celulas) {
      porFornecedor.set(c.oferta.fornecedor_id, {
        ...c,
        minDaLinha: c.efetivoUnit - menorCusto < 1e-9,
        escolhidaGA: props.escolhaGA?.[i] === c.oferta.fornecedor_id,
      })
    }
    return { insumo, porFornecedor }
  }))

const nOfertasPorFornecedor = computed(() => {
  const contagem = new Map<number, number>()
  for (const ofertas of props.cenario.ofertas_por_insumo)
    for (const o of ofertas)
      contagem.set(o.fornecedor_id, (contagem.get(o.fornecedor_id) ?? 0) + 1)
  return contagem
})

const moedaBR = (v: number) =>
  v.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' })

const pct = (v: number) => `${(v * 100).toLocaleString('pt-BR', { maximumFractionDigits: 0 })}%`

function tooltipCelula(c: Celula): string {
  const partes = [
    `Preço ${moedaBR(c.oferta.preco_unit)} + frete ${moedaBR(c.oferta.frete_unit)}`,
    `ICMS ${pct(c.aliquota)}`,
  ]
  if (c.stUnit > 0) partes.push(`ST ${moedaBR(c.stUnit)}/un (MVA ${pct(c.oferta.mva)})`)
  if (c.creditoUnit > 0) partes.push(`crédito −${moedaBR(c.creditoUnit)}/un`)
  partes.push(`→ efetivo ${moedaBR(c.efetivoUnit)}/un`)
  return partes.join(' · ')
}
</script>

<template>
  <div class="painel">
    <h2>Fornecedores</h2>
    <div class="tabela-scroll">
      <table>
        <thead>
          <tr>
            <th>Fornecedor</th>
            <th>UF</th>
            <th>Regime</th>
            <th>Origem importada</th>
            <th class="num">Capacidade</th>
            <th class="num">Insumos ofertados</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="f in cenario.fornecedores" :key="f.id">
            <td>{{ f.nome }}</td>
            <td>{{ f.estado }}</td>
            <td>
              <span v-if="f.regime === 'simples'" class="chip chip-alerta">Simples — sem crédito</span>
              <template v-else>Normal</template>
            </td>
            <td>{{ f.importado ? 'sim (ICMS 4%)' : '—' }}</td>
            <td class="num">{{ f.capacidade_total.toLocaleString('pt-BR') }} un</td>
            <td class="num">{{ nOfertasPorFornecedor.get(f.id) ?? 0 }} de {{ cenario.insumos.length }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>

  <div class="painel" style="margin-top: 16px">
    <h2>Ofertas — custo efetivo unitário (preço + frete + ST − crédito)</h2>
    <div class="tabela-scroll">
      <table class="matriz">
        <thead>
          <tr>
            <th>Insumo</th>
            <th v-for="f in cenario.fornecedores" :key="f.id">
              {{ f.nome }}<span class="th-sub">{{ f.estado }}</span>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="({ insumo, porFornecedor }) in linhas" :key="insumo.id">
            <td>
              {{ insumo.nome }}
              <span class="th-sub">{{ insumo.demanda.toLocaleString('pt-BR', { maximumFractionDigits: 0 }) }} un</span>
            </td>
            <td v-for="f in cenario.fornecedores" :key="f.id" class="celula"
              :class="{ 'escolha-ga': porFornecedor.get(f.id)?.escolhidaGA }">
              <template v-if="porFornecedor.has(f.id)">
                <div class="cel-valor" :class="{ minimo: porFornecedor.get(f.id)!.minDaLinha }"
                  :title="tooltipCelula(porFornecedor.get(f.id)!)">
                  {{ moedaBR(porFornecedor.get(f.id)!.efetivoUnit) }}
                </div>
                <div class="cel-sub" :title="tooltipCelula(porFornecedor.get(f.id)!)">
                  {{ moedaBR(porFornecedor.get(f.id)!.oferta.preco_unit) }}
                  · {{ pct(porFornecedor.get(f.id)!.aliquota) }}
                  <span v-if="porFornecedor.get(f.id)!.oferta.tem_st" class="chip chip-alerta">ST</span>
                </div>
              </template>
              <span v-else class="sem-oferta">—</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <p class="legenda-matriz">
      Valor grande = custo efetivo por unidade · valor pequeno = preço de nota e alíquota de ICMS ·
      <strong>negrito</strong> = menor custo efetivo do insumo (a escolha do guloso)
      <template v-if="escolhaGA"> · <span class="marca-ga">contorno</span> = escolha do AG</template>
      · passe o mouse para a decomposição
    </p>
  </div>
</template>

<style scoped>
.matriz .celula { min-width: 92px; }
.matriz td { vertical-align: top; }
.th-sub {
  display: block;
  font-weight: 400;
  color: var(--text-muted);
  font-size: 11px;
  text-transform: none;
  letter-spacing: 0;
}
.cel-valor { font-variant-numeric: tabular-nums; }
.cel-valor.minimo { font-weight: 700; }
.cel-sub {
  color: var(--text-muted);
  font-size: 11px;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
.sem-oferta { color: var(--text-muted); }
.celula.escolha-ga {
  box-shadow: inset 0 0 0 2px var(--accent);
  border-radius: 6px;
}
.chip {
  display: inline-block;
  font-size: 10px;
  font-weight: 700;
  padding: 0 5px;
  border-radius: 999px;
  vertical-align: 1px;
}
.chip-alerta {
  color: var(--status-critical);
  background: color-mix(in srgb, var(--status-critical) 12%, transparent);
}
.legenda-matriz {
  margin: 10px 0 0;
  font-size: 12px;
  color: var(--text-muted);
}
.marca-ga {
  box-shadow: inset 0 0 0 2px var(--accent);
  border-radius: 4px;
  padding: 0 6px;
}
</style>
