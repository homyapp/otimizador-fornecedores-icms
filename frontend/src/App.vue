<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import * as api from './api'
import type { Cenario, ParamsGA, ParamsGerador, RespostaOtimizar } from './types'
import CartoesComparacao from './components/CartoesComparacao.vue'
import GraficoConvergencia from './components/GraficoConvergencia.vue'
import TabelaEscolhas from './components/TabelaEscolhas.vue'
import VisaoCenario from './components/VisaoCenario.vue'

const paramsGerador = reactive<ParamsGerador>({
  n_insumos: 12,
  n_fornecedores: 8,
  seed: 42,
  estado_destino: 'PR',
  usar_orcamento: true,
  min_fornecedores: 3,
})

const paramsGA = reactive<ParamsGA>({
  tamanho_populacao: 100,
  max_geracoes: 200,
  taxa_mutacao: null, // null = 1/N (regra de bolso)
  taxa_crossover: 0.9,
  tipo_crossover: 'uniforme',
  n_elite: 2,
  k_torneio: 3,
  taxa_imigrantes: 0.1,
  paciencia_estagnacao: 40,
  seed: 42,
})

const cenario = ref<Cenario | null>(null)
const resposta = ref<RespostaOtimizar | null>(null)
const aba = ref<'cenario' | 'resultados'>('cenario')
const gerando = ref(false)
const otimizando = ref(false)
const erro = ref('')

// fornecedor_id escolhido pelo AG para cada insumo (marca a matriz do cenário)
const escolhaGA = computed(() => {
  if (!resposta.value || !cenario.value) return undefined
  return resposta.value.ga.solucao.genes.map(
    (gene, i) => cenario.value!.ofertas_por_insumo[i][gene].fornecedor_id)
})

const demandaTotal = computed(() =>
  cenario.value?.insumos.reduce((s, i) => s + i.demanda, 0) ?? 0)

const capacidadeTotal = computed(() =>
  cenario.value?.fornecedores.reduce((s, f) => s + f.capacidade_total, 0) ?? 0)

const espacoBusca = computed(() => {
  if (!cenario.value) return 0
  return cenario.value.ofertas_por_insumo.reduce((p, o) => p * o.length, 1)
})

async function gerar() {
  erro.value = ''
  gerando.value = true
  try {
    cenario.value = await api.gerarCenario({ ...paramsGerador })
    resposta.value = null // cenário novo invalida o resultado anterior
    aba.value = 'cenario'
  } catch (e) {
    erro.value = String(e)
  } finally {
    gerando.value = false
  }
}

async function rodarOtimizacao() {
  if (!cenario.value) return
  erro.value = ''
  otimizando.value = true
  try {
    resposta.value = await api.otimizar(cenario.value, { ...paramsGA })
    aba.value = 'resultados'
  } catch (e) {
    erro.value = String(e)
  } finally {
    otimizando.value = false
  }
}

const moedaBR = (v: number) =>
  v.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 })
</script>

<template>
  <header class="cabecalho">
    <h1>Otimizador de Planejamento Tributário — Algoritmo Genético</h1>
    <p>Escolha de fornecedores com aproveitamento de crédito de ICMS · Sistemas Inteligentes Aplicados</p>
  </header>

  <main class="layout">
    <aside>
      <section class="painel">
        <h2>1 · Cenário simulado</h2>
        <div class="campo-linha">
          <div class="campo">
            <label for="n-insumos">Insumos</label>
            <input id="n-insumos" v-model.number="paramsGerador.n_insumos" type="number" min="1" max="50" />
          </div>
          <div class="campo">
            <label for="n-forn">Fornecedores</label>
            <input id="n-forn" v-model.number="paramsGerador.n_fornecedores" type="number" min="2" max="30" />
          </div>
        </div>
        <div class="campo-linha">
          <div class="campo">
            <label for="seed-cenario">Seed</label>
            <input id="seed-cenario" v-model.number="paramsGerador.seed" type="number" />
          </div>
          <div class="campo">
            <label for="min-forn">Mín. fornecedores</label>
            <input id="min-forn" v-model.number="paramsGerador.min_fornecedores" type="number" min="1" />
          </div>
        </div>
        <div class="campo campo-check">
          <input id="usar-orc" v-model="paramsGerador.usar_orcamento" type="checkbox" />
          <label for="usar-orc">Restrição de orçamento</label>
        </div>
        <button :disabled="gerando" @click="gerar">
          {{ gerando ? 'Gerando…' : 'Gerar cenário' }}
        </button>

        <div v-if="cenario" class="resumo-cenario" style="margin-top: 12px">
          <div><dt>Demanda total</dt><dd>{{ demandaTotal.toLocaleString('pt-BR') }} un</dd></div>
          <div><dt>Capacidade total</dt><dd>{{ capacidadeTotal.toLocaleString('pt-BR') }} un</dd></div>
          <div v-if="cenario.orcamento"><dt>Orçamento</dt><dd>{{ moedaBR(cenario.orcamento) }}</dd></div>
          <div><dt>Combinações</dt><dd>{{ espacoBusca > 1e6 ? espacoBusca.toExponential(1) : espacoBusca.toLocaleString('pt-BR') }}</dd></div>
        </div>
      </section>

      <section class="painel">
        <h2>2 · Parâmetros do AG</h2>
        <div class="campo-linha">
          <div class="campo">
            <label for="pop">População</label>
            <input id="pop" v-model.number="paramsGA.tamanho_populacao" type="number" min="10" max="1000" />
          </div>
          <div class="campo">
            <label for="ger">Gerações (máx.)</label>
            <input id="ger" v-model.number="paramsGA.max_geracoes" type="number" min="1" max="2000" />
          </div>
        </div>
        <div class="campo-linha">
          <div class="campo">
            <label for="mut">Mutação (vazio = 1/N)</label>
            <input id="mut" v-model.number="paramsGA.taxa_mutacao" type="number" step="0.01" min="0" max="1"
              placeholder="1/N" />
          </div>
          <div class="campo">
            <label for="cross">Crossover</label>
            <input id="cross" v-model.number="paramsGA.taxa_crossover" type="number" step="0.05" min="0" max="1" />
          </div>
        </div>
        <div class="campo">
          <label for="tipo-cross">Tipo de crossover</label>
          <select id="tipo-cross" v-model="paramsGA.tipo_crossover">
            <option value="uniforme">Uniforme</option>
            <option value="um_ponto">1 ponto</option>
          </select>
        </div>
        <div class="campo-linha">
          <div class="campo">
            <label for="elite">Elitismo</label>
            <input id="elite" v-model.number="paramsGA.n_elite" type="number" min="0" max="50" />
          </div>
          <div class="campo">
            <label for="torneio">Torneio (k)</label>
            <input id="torneio" v-model.number="paramsGA.k_torneio" type="number" min="2" max="10" />
          </div>
        </div>
        <div class="campo-linha">
          <div class="campo">
            <label for="imigrantes">Imigrantes</label>
            <input id="imigrantes" v-model.number="paramsGA.taxa_imigrantes" type="number"
              step="0.05" min="0" max="0.5" title="Fração da população substituída por indivíduos aleatórios a cada geração (diversidade)" />
          </div>
          <div class="campo">
            <label for="pac">Paciência</label>
            <input id="pac" v-model.number="paramsGA.paciencia_estagnacao" type="number" min="1" />
          </div>
        </div>
        <div class="campo-linha">
          <div class="campo">
            <label for="seed-ga">Seed do AG</label>
            <input id="seed-ga" v-model.number="paramsGA.seed" type="number" />
          </div>
        </div>
        <button :disabled="!cenario || otimizando" @click="rodarOtimizacao">
          {{ otimizando ? 'Otimizando…' : 'Otimizar' }}
        </button>
        <p v-if="!cenario" class="resumo-cenario" style="margin-top: 8px">
          Gere um cenário primeiro.
        </p>
      </section>

      <div v-if="erro" class="erro">{{ erro }}</div>
    </aside>

    <section>
      <nav v-if="cenario" class="abas" aria-label="Visualização">
        <button type="button" class="aba" :class="{ ativa: aba === 'cenario' }"
          @click="aba = 'cenario'">Cenário (dados)</button>
        <button type="button" class="aba" :class="{ ativa: aba === 'resultados' }"
          :disabled="!resposta" @click="aba = 'resultados'">
          Resultados{{ resposta ? '' : ' — otimize primeiro' }}
        </button>
      </nav>

      <template v-if="cenario && aba === 'cenario'">
        <VisaoCenario :cenario="cenario" :escolhaGA="escolhaGA" />
      </template>
      <template v-else-if="resposta && aba === 'resultados'">
        <CartoesComparacao :resposta="resposta" />
        <GraficoConvergencia :historico="resposta.ga.historico" />
        <div style="height: 16px"></div>
        <TabelaEscolhas :detalhes="resposta.ga.solucao.detalhes" />
      </template>
      <div v-if="!cenario" class="painel vazio">
        <h3>Como funciona a demonstração</h3>
        <p class="passo">1 · Gere um cenário simulado (insumos, fornecedores, regras de ICMS)</p>
        <p class="passo">2 · Ajuste os parâmetros do algoritmo genético</p>
        <p class="passo">3 · Otimize e compare com guloso, busca aleatória e força bruta</p>
      </div>
    </section>
  </main>
</template>
