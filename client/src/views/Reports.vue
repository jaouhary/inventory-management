<template>
  <div class="reports">
    <div class="page-header">
      <h2>{{ t('reports.title') }}</h2>
      <p>{{ t('reports.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else-if="isEmpty" class="card">
      <p class="empty-state">{{ t('reports.noData') }}</p>
    </div>
    <div v-else>
      <!-- Quarterly Performance -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('reports.quarterly.title') }}</h3>
        </div>
        <div class="table-container">
          <table class="reports-table">
            <thead>
              <tr>
                <th>{{ t('reports.quarterly.quarter') }}</th>
                <th class="num">{{ t('reports.quarterly.totalOrders') }}</th>
                <th class="num">{{ t('reports.quarterly.totalRevenue') }}</th>
                <th class="num">{{ t('reports.quarterly.avgOrderValue') }}</th>
                <th class="num">{{ t('reports.quarterly.fulfillmentRate') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="q in quarterlyData" :key="q.quarter">
                <td><strong>{{ q.quarter }}</strong></td>
                <td class="num">{{ q.total_orders }}</td>
                <td class="num">{{ formatCurrency(q.total_revenue, currentCurrency) }}</td>
                <td class="num">{{ formatCurrencyWithDecimals(q.avg_order_value ?? 0, currentCurrency, 2) }}</td>
                <td class="num">
                  <span v-if="q.fulfillment_rate != null" :class="getFulfillmentClass(q.fulfillment_rate)">
                    {{ q.fulfillment_rate }}%
                  </span>
                  <span v-else>-</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Monthly Trends Chart -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('reports.trend.title') }}</h3>
        </div>
        <div class="chart-container">
          <div class="bar-chart">
            <div v-for="bar in chartBars" :key="bar.month" class="bar-wrapper">
              <div class="bar-container">
                <div
                  class="bar"
                  role="img"
                  :style="{ height: bar.height + 'px' }"
                  :title="bar.label"
                  :aria-label="bar.label"
                ></div>
              </div>
              <div class="bar-label">{{ bar.monthLabel }}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- Month-over-Month Comparison -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('reports.mom.title') }}</h3>
        </div>
        <div class="table-container">
          <table class="reports-table">
            <thead>
              <tr>
                <th>{{ t('reports.mom.month') }}</th>
                <th class="num">{{ t('reports.mom.orders') }}</th>
                <th class="num">{{ t('reports.mom.revenue') }}</th>
                <th class="num">{{ t('reports.mom.change') }}</th>
                <th class="num">{{ t('reports.mom.growthRate') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in monthRows" :key="row.month">
                <td><strong>{{ row.monthLabel }}</strong></td>
                <td class="num">{{ row.order_count }}</td>
                <td class="num">{{ formatCurrency(row.revenue, currentCurrency) }}</td>
                <td class="num">
                  <span v-if="row.hasPrevious" :class="row.changeClass">{{ row.changeText }}</span>
                  <span v-else>-</span>
                </td>
                <td class="num">
                  <span v-if="row.hasPrevious" :class="row.changeClass">{{ row.growthText }}</span>
                  <span v-else>-</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Summary Stats (cover whatever period the active filters select) -->
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.stats.totalRevenue') }}</div>
          <div class="stat-value">{{ formatCurrency(totalRevenue, currentCurrency) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.stats.avgMonthlyRevenue') }}</div>
          <div class="stat-value">{{ formatCurrency(avgMonthlyRevenue, currentCurrency) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.stats.totalOrders') }}</div>
          <div class="stat-value">{{ totalOrders }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.stats.bestQuarter') }}</div>
          <div class="stat-value">{{ bestQuarter || '-' }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

const { t, currentCurrency } = useI18n()

const { selectedPeriod, selectedLocation, selectedCategory, selectedStatus, getCurrentFilters } = useFilters()

const loading = ref(true)
const error = ref(null)
const quarterlyData = ref([])
const monthlyData = ref([])

const CHART_MAX_HEIGHT = 200
const MONTH_KEYS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']

// Request counter: only the most recent load may write results, so a slow
// response from an older filter selection cannot overwrite a newer one.
let requestId = 0

const loadData = async () => {
  const myRequest = ++requestId
  loading.value = true
  error.value = null
  try {
    const filters = getCurrentFilters()
    const [quarterly, monthly] = await Promise.all([
      api.getQuarterlyReports(filters),
      api.getMonthlyTrends(filters)
    ])
    if (myRequest !== requestId) return
    quarterlyData.value = quarterly || []
    monthlyData.value = monthly || []
  } catch (err) {
    if (myRequest !== requestId) return
    console.error('Error loading reports:', err)
    error.value = t('reports.loadError')
  } finally {
    // Only the latest request controls the loading flag
    if (myRequest === requestId) loading.value = false
  }
}

onMounted(loadData)
watch([selectedPeriod, selectedLocation, selectedCategory, selectedStatus], loadData)

// Filters can legitimately yield no quarters and no months
const isEmpty = computed(() => quarterlyData.value.length === 0 && monthlyData.value.length === 0)

// Convert 'YYYY-MM' to a localized label; falls back to the raw string if malformed
const formatMonth = (monthStr) => {
  const [year, month] = String(monthStr).split('-')
  const key = MONTH_KEYS[parseInt(month, 10) - 1]
  if (!year || !key) return String(monthStr)
  return t('reports.monthYear', { month: t(`months.${key}`), year })
}

// Signed currency amount, e.g. "+$1,234.00" / "-¥5,000". The sign is added here
// because the currency helpers format the absolute value only.
const formatSignedCurrency = (change) => {
  const abs = formatCurrencyWithDecimals(Math.abs(change), currentCurrency.value, 2)
  // A change that rounds to zero in the display currency (e.g. under ¥1) gets no
  // sign, so it reads "¥0" rather than "+¥0"
  if (!/[1-9]/.test(abs)) return abs
  if (change > 0) return '+' + abs
  if (change < 0) return '-' + abs
  return abs
}

const getFulfillmentClass = (rate) => {
  if (rate >= 90) return 'badge success'
  if (rate >= 75) return 'badge warning'
  return 'badge danger'
}

// Summary stats
const totalRevenue = computed(() => monthlyData.value.reduce((sum, m) => sum + m.revenue, 0))
const totalOrders = computed(() => monthlyData.value.reduce((sum, m) => sum + m.order_count, 0))
const avgMonthlyRevenue = computed(() =>
  monthlyData.value.length > 0 ? totalRevenue.value / monthlyData.value.length : 0
)
const bestQuarter = computed(() => {
  let best = null
  for (const q of quarterlyData.value) {
    if (q.total_revenue > 0 && (!best || q.total_revenue > best.total_revenue)) best = q
  }
  return best ? best.quarter : ''
})

// Max revenue computed once; bar heights are scaled against it
const maxRevenue = computed(() => Math.max(0, ...monthlyData.value.map(m => m.revenue)))

const chartBars = computed(() =>
  monthlyData.value.map(m => {
    const monthLabel = formatMonth(m.month)
    return {
      month: m.month,
      monthLabel,
      height: maxRevenue.value > 0 ? (m.revenue / maxRevenue.value) * CHART_MAX_HEIGHT : 0,
      label: t('reports.trend.barLabel', { month: monthLabel, value: formatCurrency(m.revenue, currentCurrency.value) })
    }
  })
)

// Month-over-month rows; each row is compared with the previous entry in the
// (possibly filtered) list, so gaps in months compare against the prior available month.
const monthRows = computed(() =>
  monthlyData.value.map((m, i) => {
    const prev = i > 0 ? monthlyData.value[i - 1] : null
    const row = { ...m, monthLabel: formatMonth(m.month), hasPrevious: !!prev, changeText: '', growthText: '', changeClass: '' }
    if (prev) {
      const change = m.revenue - prev.revenue
      row.changeText = formatSignedCurrency(change)
      row.changeClass = change > 0 ? 'positive-change' : change < 0 ? 'negative-change' : ''
      // Growth is undefined when the previous month had no revenue
      if (prev.revenue === 0) {
        row.growthText = t('reports.mom.notAvailable')
      } else {
        const rate = (change / prev.revenue) * 100
        row.growthText = (rate > 0 ? '+' : '') + rate.toFixed(1) + '%'
      }
    }
    return row
  })
)
</script>

<style scoped>
/* .card, .card-header, tables, .stat-card, .badge, .loading and .error come from App.vue.
   Only the bar chart and change colors are view-specific. */

/* Chart container: consistent card padding comes from .card, so only the chart area is sized here */
.chart-container {
  padding: var(--space-4) 0 var(--space-6);
  min-height: 300px;
  /* Narrow screens scroll the chart sideways instead of squashing 12 bars */
  overflow-x: auto;
}

.bar-chart {
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  height: 250px;
  gap: var(--space-2);
  min-width: 480px;
}

.bar-wrapper {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
  max-width: 80px;
}

/* Light baseline under the bars, matching the muted gridline style used by the other charts */
.bar-container {
  height: 200px;
  display: flex;
  align-items: flex-end;
  width: 100%;
  border-bottom: 1px solid var(--color-border);
}

.bar {
  width: 100%;
  background: var(--color-info);
  border-radius: var(--radius-sm) var(--radius-sm) 0 0;
  transition: background-color var(--transition-base);
  cursor: pointer;
}

.bar:hover {
  background: var(--color-info-text);
}

.bar-label {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  text-align: center;
  transform: rotate(-45deg);
  white-space: nowrap;
  margin-top: var(--space-6);
}

.empty-state {
  padding: var(--space-6);
  text-align: center;
  color: var(--color-text-muted);
}

.positive-change {
  color: var(--color-success-text);
  font-weight: var(--weight-semibold);
}

.negative-change {
  color: var(--color-danger-text);
  font-weight: var(--weight-semibold);
}
</style>
