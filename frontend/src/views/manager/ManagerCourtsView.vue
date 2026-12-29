<script setup>
import { computed, ref } from 'vue'
import PricingForm from '../../components/manager/PricingForm.vue'
import OperatingHoursEditor from '../../components/manager/OperatingHoursEditor.vue'
import DemoNoticeBanner from '../../components/common/DemoNoticeBanner.vue'
import ConfirmDialog from '../../components/common/ConfirmDialog.vue'
import PriceText from '../../components/common/PriceText.vue'
import { DEMO_COURTS } from '../../data/demoFixtures'

const courts = ref(
  DEMO_COURTS.map((court) => ({
    ...court,
    pricing: { ...court.pricing },
    operating_hours: court.operating_hours.map((row) => ({ ...row })),
  })),
)

const selectedCourtId = ref(courts.value[0]?.id ?? null)
const activeTab = ref('pricing')
const notice = ref('')
const toggleDialogOpen = ref(false)

const selectedCourt = computed(() =>
  courts.value.find((court) => court.id === selectedCourtId.value) || null,
)

function handleSavePricing(nextPricing) {
  if (!selectedCourt.value) return
  selectedCourt.value.pricing = { ...nextPricing }
  notice.value = `Pratinjau lokal: tarif ${selectedCourt.value.name} diperbarui (belum tersimpan ke PostgreSQL).`
}

function handleSaveHours(nextSchedule) {
  if (!selectedCourt.value) return
  selectedCourt.value.operating_hours = nextSchedule
  notice.value = `Pratinjau lokal: jam operasional ${selectedCourt.value.name} diperbarui (belum tersimpan ke PostgreSQL).`
}

function confirmToggleActive() {
  if (!selectedCourt.value) return
  selectedCourt.value.is_active = !selectedCourt.value.is_active
  toggleDialogOpen.value = false
  notice.value = `Pratinjau lokal: status ${selectedCourt.value.name} diubah menjadi ${selectedCourt.value.is_active ? 'Aktif' : 'Nonaktif'}.`
}
</script>

<template>
  <div class="manager-stack">
    <header class="page-heading">
      <h1 class="display-heading page-title">Lapangan, Harga &amp; Jam Operasional</h1>
      <p class="muted-text">
        Nonaktifkan lapangan alih-alih menghapus bila memiliki riwayat booking.
      </p>
    </header>

    <DemoNoticeBanner />

    <p v-if="notice" class="info-banner" role="status">{{ notice }}</p>

    <div class="courts-layout">
      <section class="surface-card list-card" aria-label="Daftar lapangan">
        <h2 class="section-label">Daftar Lapangan (Contoh)</h2>
        <div class="court-list">
          <button
            v-for="court in courts"
            :key="court.id"
            type="button"
            class="court-item"
            :class="{ selected: court.id === selectedCourtId }"
            @click="selectedCourtId = court.id"
          >
            <div class="item-top">
              <strong>{{ court.name }}</strong>
              <span class="state-chip" :class="court.is_active ? 'on' : 'off'">
                {{ court.is_active ? 'Aktif' : 'Nonaktif' }}
              </span>
            </div>
            <span class="muted-text item-price">
              Sen–Jum: <PriceText :amount="court.pricing.weekday" />
            </span>
          </button>
        </div>
      </section>

      <section v-if="selectedCourt" class="surface-card editor-card">
        <header class="editor-head">
          <div>
            <h2 class="editor-title">{{ selectedCourt.name }}</h2>
            <p class="muted-text item-price">{{ selectedCourt.description }}</p>
          </div>
          <button class="btn btn-secondary" type="button" @click="toggleDialogOpen = true">
            {{ selectedCourt.is_active ? 'Nonaktifkan' : 'Aktifkan' }}
          </button>
        </header>

        <div class="tabs" role="tablist" aria-label="Pengaturan lapangan">
          <button
            type="button"
            role="tab"
            class="tab-btn"
            :aria-selected="activeTab === 'pricing'"
            :class="{ active: activeTab === 'pricing' }"
            @click="activeTab = 'pricing'"
          >
            Harga
          </button>
          <button
            type="button"
            role="tab"
            class="tab-btn"
            :aria-selected="activeTab === 'hours'"
            :class="{ active: activeTab === 'hours' }"
            @click="activeTab = 'hours'"
          >
            Jam Operasional
          </button>
        </div>

        <PricingForm
          v-if="activeTab === 'pricing'"
          :pricing="selectedCourt.pricing"
          @save="handleSavePricing"
        />

        <OperatingHoursEditor
          v-else
          :schedule="selectedCourt.operating_hours"
          @save="handleSaveHours"
        />
      </section>
    </div>

    <ConfirmDialog
      :open="toggleDialogOpen"
      :title="selectedCourt?.is_active ? 'Nonaktifkan Lapangan?' : 'Aktifkan Lapangan?'"
      message="Lapangan nonaktif disembunyikan dari pencarian publik dan tidak dapat menerima booking baru."
      :destructive="Boolean(selectedCourt?.is_active)"
      @cancel="toggleDialogOpen = false"
      @confirm="confirmToggleActive"
    />
  </div>
</template>

<style scoped>
.manager-stack { display: grid; gap: var(--space-5); }
.page-heading { display: grid; gap: var(--space-2); }
.page-title { font-size: clamp(1.6rem, 3vw, 2.2rem); }
.info-banner {
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-input);
  border: 1px solid var(--color-info);
  background-color: var(--color-info-bg);
  color: var(--color-info);
  font-size: 0.875rem;
}
.courts-layout { display: grid; gap: var(--space-5); align-items: start; }
.list-card, .editor-card { display: grid; gap: var(--space-4); }
.section-label { font-size: 1rem; }
.court-list { display: grid; gap: var(--space-2); }
.court-item {
  display: grid;
  gap: var(--space-1);
  padding: var(--space-3);
  border-radius: var(--radius-input);
  border: 1px solid var(--color-border);
  background-color: var(--color-white);
  text-align: left;
  cursor: pointer;
}
.court-item.selected { background-color: var(--color-surface-muted); border-color: var(--color-ink); }
.item-top { display: flex; flex-wrap: wrap; justify-content: space-between; gap: var(--space-2); font-size: 0.9rem; }
.item-price { font-size: 0.8125rem; }
.state-chip { padding: 0.1rem 0.55rem; border-radius: var(--radius-pill); border: 1px solid currentColor; font-size: 0.72rem; font-weight: 600; }
.state-chip.on { color: var(--color-success); background-color: var(--color-success-bg); }
.state-chip.off { color: var(--color-text-secondary); background-color: var(--color-surface-muted); }
.editor-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start; gap: var(--space-3); }
.editor-title { font-size: 1.15rem; }
.tabs { display: flex; gap: var(--space-2); border-bottom: 1px solid var(--color-border); padding-bottom: var(--space-2); }
.tab-btn {
  padding: 0.45rem 1rem;
  border-radius: var(--radius-pill);
  border: 1px solid transparent;
  background: transparent;
  font-weight: 600;
  font-size: 0.875rem;
  cursor: pointer;
}
.tab-btn.active { background-color: var(--color-accent); color: var(--color-ink); border-color: var(--color-ink); }
@media (min-width: 1280px) {
  .courts-layout { grid-template-columns: 320px 1fr; }
}
</style>
