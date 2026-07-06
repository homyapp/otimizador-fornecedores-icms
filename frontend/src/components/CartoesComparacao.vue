<script setup lang="ts">
// Resumo do resultado: cartão-herói do AG + espaço de busca, e os baselines
// como linhas compactas de comparação (uma por método).
import { computed } from 'vue'
import type { RespostaOtimizar, ResultadoBaseline, Solucao } from '../types'

const props = defineProps<{ resposta: RespostaOtimizar }>()

const NOMES: Record<string, string> = {
  guloso: 'Guloso (mais barato)',
  aleatorio: 'Busca aleatória',
  forca_bruta: 'Força bruta',
}

const ga = computed(() => props.resposta.ga)

// Quanto o baseline é pior que o AG, sobre o custo penalizado (a métrica
// que os algoritmos otimizam) — explicado uma vez na nota de rodapé.
function deltaVsGA(b: ResultadoBaseline): number | null {
  if (!b.solucao) return null
  const custoGA = ga.value.solucao.custo_penalizado
  return ((b.solucao.custo_penalizado - custoGA) / custoGA) * 100
}

function notaCurta(b: ResultadoBaseline): string {
  if (b.metodo === 'forca_bruta')
    return b.solucao ? 'ótimo global garantido' : `inviável acima de 2×10⁶ combinações`
  if (b.metodo === 'aleatorio') return 'mesmo nº de avaliações do AG'
  return 'menor custo por insumo, ignora restrições globais'
}

function descreveViolacoes(s: Solucao): string {
  const v = s.violacoes
  const partes: string[] = []
  if (v.excesso_capacidade > 0)
    partes.push(`capacidade +${v.excesso_capacidade.toLocaleString('pt-BR', { maximumFractionDigits: 0 })} un`)
  if (v.excesso_orcamento > 0) partes.push(`orçamento +${moedaBR(v.excesso_orcamento)}`)
  if (v.fornecedores_faltantes > 0) partes.push(`faltam ${v.fornecedores_faltantes} fornecedores`)
  return partes.join(' · ')
}

const moedaBR = (v: number) =>
  v.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 })

const pctBR = (v: number) =>
  `${v > 0 ? '+' : ''}${v.toLocaleString('pt-BR', { maximumFractionDigits: 2 })}%`

const espacoBusca = computed(() => {
  const n = props.resposta.tamanho_espaco_busca
  return n > 1e6 ? n.toExponential(2).replace('e+', ' × 10^') : n.toLocaleString('pt-BR')
})

// "o AG olhou 1 em cada X combinações" — contexto do tamanho do problema
const fracaoExplorada = computed(() => {
  const razao = props.resposta.tamanho_espaco_busca / ga.value.avaliacoes
  if (razao < 1000) return null
  return new Intl.NumberFormat('pt-BR', { notation: 'compact', compactDisplay: 'long', maximumFractionDigits: 1 }).format(razao)
})
</script>

<template>
  <div class="cartoes-topo">
    <div class="cartao destaque">
      <div class="metodo">Algoritmo genético</div>
      <div class="valor">{{ moedaBR(ga.solucao.custo_efetivo) }}</div>
      <span class="selo" :class="ga.solucao.viavel ? 'viavel' : 'inviavel'">
        {{ ga.solucao.viavel ? '✓ viável' : '✗ inviável' }}
      </span>
      <span v-if="!ga.solucao.viavel" class="nota violacao">
        {{ descreveViolacoes(ga.solucao) }}
      </span>
      <div class="nota">
        {{ ga.geracoes_executadas }} gerações · {{ ga.tempo_ms.toLocaleString('pt-BR') }} ms ·
        parou por {{ ga.parou_por === 'estagnacao' ? 'estagnação' : 'limite de gerações' }}
      </div>
    </div>

    <div class="cartao">
      <div class="metodo">Espaço de busca</div>
      <div class="valor">{{ espacoBusca }}</div>
      <div class="nota">
        combinações · AG avaliou {{ ga.avaliacoes.toLocaleString('pt-BR') }}<template v-if="fracaoExplorada">
          — 1 em cada {{ fracaoExplorada }}</template>
      </div>
    </div>
  </div>

  <div class="painel painel-baselines">
    <h2>Comparação com baselines</h2>
    <div v-for="b in resposta.baselines" :key="b.metodo" class="linha-baseline">
      <span class="lb-metodo">{{ NOMES[b.metodo] }}</span>
      <template v-if="b.solucao">
        <span class="lb-valor">{{ moedaBR(b.solucao.custo_efetivo) }}</span>
        <span class="selo" :class="b.solucao.viavel ? 'viavel' : 'inviavel'">
          {{ b.solucao.viavel ? '✓ viável' : '✗ inviável' }}
        </span>
        <span v-if="deltaVsGA(b)! > 0.005" class="lb-delta pior">{{ pctBR(deltaVsGA(b)!) }} vs AG</span>
        <span v-else-if="b.metodo === 'forca_bruta'" class="lb-delta igual">AG encontrou o ótimo (gap 0%)</span>
        <span v-else class="lb-delta igual">empate com o AG</span>
        <span class="lb-nota" :title="b.observacao">
          <template v-if="!b.solucao.viavel">{{ descreveViolacoes(b.solucao) }} · </template>{{ notaCurta(b) }}
        </span>
      </template>
      <template v-else>
        <span class="lb-valor">—</span>
        <span class="lb-nota" :title="b.observacao">{{ notaCurta(b) }}</span>
      </template>
    </div>
    <p class="lb-rodape">
      Δ% calculado sobre o <strong>custo penalizado</strong>: violação de restrição vira
      penalidade somada ao custo — é a métrica que os algoritmos otimizam.
    </p>
  </div>
  <div style="height: 16px"></div>
</template>

<style scoped>
.cartoes-topo {
  display: grid;
  grid-template-columns: minmax(280px, 1.5fr) minmax(230px, 1fr);
  gap: 12px;
  margin-bottom: 16px;
}
@media (max-width: 700px) {
  .cartoes-topo { grid-template-columns: 1fr; }
}
.cartao .nota.violacao { display: inline; margin-left: 8px; }

.painel-baselines h2 { margin-bottom: 6px; }

.linha-baseline {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 9px 0;
  border-bottom: 1px solid var(--gridline);
  flex-wrap: wrap;
}
.linha-baseline:last-of-type { border-bottom: none; }

.lb-metodo { flex: 0 0 165px; font-weight: 600; }
.lb-valor {
  flex: 0 0 90px;
  text-align: right;
  font-variant-numeric: tabular-nums;
  font-weight: 700;
  font-size: 15px;
}
.lb-delta { font-weight: 600; font-size: 12.5px; white-space: nowrap; }
.lb-delta.pior { color: var(--status-critical); }
.lb-delta.igual { color: var(--status-good); }
.lb-nota {
  flex: 1 1 200px;
  min-width: 0;
  color: var(--text-muted);
  font-size: 12.5px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.lb-rodape {
  margin: 10px 0 0;
  font-size: 12px;
  color: var(--text-muted);
}
</style>
