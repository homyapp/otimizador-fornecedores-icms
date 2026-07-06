<script setup lang="ts">
// Tabela com a decomposição do custo da melhor solução, insumo por insumo.
import { computed } from 'vue'
import type { DetalheEscolha } from '../types'

const props = defineProps<{ detalhes: DetalheEscolha[] }>()

const moedaBR = (v: number) =>
  v.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 })

const pct = (v: number) => `${(v * 100).toLocaleString('pt-BR', { maximumFractionDigits: 0 })}%`

const totais = computed(() => ({
  produto: props.detalhes.reduce((s, d) => s + d.custo_produto, 0),
  frete: props.detalhes.reduce((s, d) => s + d.custo_frete, 0),
  st: props.detalhes.reduce((s, d) => s + d.custo_st, 0),
  credito: props.detalhes.reduce((s, d) => s + d.credito_icms, 0),
  efetivo: props.detalhes.reduce((s, d) => s + d.custo_efetivo, 0),
}))
</script>

<template>
  <div class="painel">
    <h2>Melhor solução — escolha por insumo</h2>
    <div class="tabela-scroll">
      <table>
        <thead>
          <tr>
            <th>Insumo</th>
            <th class="num">Demanda</th>
            <th>Fornecedor</th>
            <th>UF</th>
            <th class="num">Alíq. ICMS</th>
            <th class="num">Produto</th>
            <th class="num">Frete</th>
            <th class="num">ICMS-ST</th>
            <th class="num">Crédito ICMS</th>
            <th class="num">Custo efetivo</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="d in detalhes" :key="d.insumo">
            <td>{{ d.insumo }}</td>
            <td class="num">{{ d.demanda.toLocaleString('pt-BR', { maximumFractionDigits: 0 }) }}</td>
            <td>{{ d.fornecedor }}</td>
            <td>{{ d.estado }}</td>
            <td class="num">{{ pct(d.aliquota_icms) }}</td>
            <td class="num">{{ moedaBR(d.custo_produto) }}</td>
            <td class="num">{{ moedaBR(d.custo_frete) }}</td>
            <td class="num">{{ d.custo_st > 0 ? moedaBR(d.custo_st) : '—' }}</td>
            <td class="num" :class="{ credito: d.credito_icms > 0 }">
              {{ d.credito_icms > 0 ? `− ${moedaBR(d.credito_icms)}` : '—' }}
            </td>
            <td class="num"><strong>{{ moedaBR(d.custo_efetivo) }}</strong></td>
          </tr>
          <tr class="total">
            <td colspan="5">Total</td>
            <td class="num">{{ moedaBR(totais.produto) }}</td>
            <td class="num">{{ moedaBR(totais.frete) }}</td>
            <td class="num">{{ totais.st > 0 ? moedaBR(totais.st) : '—' }}</td>
            <td class="num credito">− {{ moedaBR(totais.credito) }}</td>
            <td class="num">{{ moedaBR(totais.efetivo) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
