<script setup lang="ts">
// Curva de convergência do AG: melhor custo e custo médio por geração.
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { Chart } from 'chart.js/auto'
import type { GeracaoInfo } from '../types'

const props = defineProps<{ historico: GeracaoInfo[] }>()

const canvas = ref<HTMLCanvasElement | null>(null)
let chart: Chart | null = null

// Lê as variáveis de tema do CSS para o Chart.js (que não entende var()).
function cores() {
  const css = getComputedStyle(document.documentElement)
  const v = (nome: string) => css.getPropertyValue(nome).trim()
  return {
    serie1: v('--series-1'),
    serie2: v('--series-2'),
    grid: v('--gridline'),
    eixo: v('--text-muted'),
    ink: v('--text-secondary'),
    surface: v('--surface-1'),
  }
}

// Rótulo direto no fim de cada linha (regra de "relief" p/ contraste da série 2,
// texto em tinta de texto — nunca na cor da série).
const rotulosDiretos = {
  id: 'rotulosDiretos',
  afterDatasetsDraw(c: Chart) {
    const { ctx } = c
    const cor = cores()
    ctx.save()
    ctx.font = '600 11px system-ui, sans-serif'
    ctx.fillStyle = cor.ink
    ctx.textBaseline = 'middle'
    c.data.datasets.forEach((ds, i) => {
      const meta = c.getDatasetMeta(i)
      const ultimo = meta.data[meta.data.length - 1]
      if (ultimo) ctx.fillText(String(ds.label), ultimo.x + 8, ultimo.y)
    })
    ctx.restore()
  },
}

function montar() {
  if (!canvas.value) return
  chart?.destroy()
  const cor = cores()

  chart = new Chart(canvas.value, {
    type: 'line',
    data: dados(),
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 400 },
      layout: { padding: { right: 90 } }, // espaço p/ rótulos diretos
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: {
          position: 'top',
          align: 'end',
          labels: { color: cor.ink, boxWidth: 14, boxHeight: 3, usePointStyle: false },
        },
        tooltip: {
          backgroundColor: cor.surface,
          titleColor: cor.ink,
          bodyColor: cor.ink,
          borderColor: cor.grid,
          borderWidth: 1,
          callbacks: {
            title: (itens) => `Geração ${itens[0].label}`,
            label: (item) =>
              `${item.dataset.label}: ${moedaBR(item.parsed.y ?? 0)}`,
          },
        },
      },
      scales: {
        x: {
          title: { display: true, text: 'Geração', color: cor.eixo, font: { size: 11 } },
          grid: { display: false },
          border: { color: cor.grid },
          ticks: { color: cor.eixo, maxTicksLimit: 12, font: { size: 11 } },
        },
        y: {
          title: { display: true, text: 'Custo penalizado (R$)', color: cor.eixo, font: { size: 11 } },
          grid: { color: cor.grid },
          border: { display: false },
          ticks: {
            color: cor.eixo,
            font: { size: 11 },
            callback: (v) => compactoBR(Number(v)),
          },
        },
      },
    },
    plugins: [rotulosDiretos],
  })
}

function dados() {
  const cor = cores()
  return {
    labels: props.historico.map((g) => g.geracao),
    datasets: [
      {
        label: 'Melhor custo',
        data: props.historico.map((g) => g.melhor_custo),
        borderColor: cor.serie1,
        backgroundColor: cor.serie1,
        borderWidth: 2,
        pointRadius: 0,
        pointHoverRadius: 4,
        tension: 0,
      },
      {
        label: 'Custo médio',
        data: props.historico.map((g) => g.custo_medio),
        borderColor: cor.serie2,
        backgroundColor: cor.serie2,
        borderWidth: 2,
        pointRadius: 0,
        pointHoverRadius: 4,
        tension: 0,
      },
    ],
  }
}

const moedaBR = (v: number) =>
  v.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 })

const compactoBR = (v: number) =>
  v >= 1000 ? `${(v / 1000).toLocaleString('pt-BR', { maximumFractionDigits: 0 })} mil` : String(v)

watch(() => props.historico, montar, { deep: false })

const esquema = window.matchMedia('(prefers-color-scheme: dark)')
onMounted(() => {
  montar()
  esquema.addEventListener('change', montar)
})
onBeforeUnmount(() => {
  esquema.removeEventListener('change', montar)
  chart?.destroy()
})
</script>

<template>
  <div class="painel">
    <h2>Convergência do algoritmo genético</h2>
    <div class="grafico-wrap">
      <canvas ref="canvas" role="img"
        aria-label="Gráfico de linha: melhor custo e custo médio da população por geração"></canvas>
    </div>
  </div>
</template>

<style scoped>
.grafico-wrap { height: 300px; position: relative; }
</style>
