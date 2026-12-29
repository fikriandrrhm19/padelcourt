<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  open: {
    type: Boolean,
    default: false,
  },
  title: {
    type: String,
    required: true,
  },
  message: {
    type: String,
    required: true,
  },
  confirmLabel: {
    type: String,
    default: 'Ya, Lanjutkan',
  },
  cancelLabel: {
    type: String,
    default: 'Batal',
  },
  destructive: {
    type: Boolean,
    default: false,
  },
  showNoteField: {
    type: Boolean,
    default: false,
  },
  noteLabel: {
    type: String,
    default: 'Catatan (opsional)',
  },
})

const emit = defineEmits(['confirm', 'cancel'])
const note = ref('')

watch(
  () => props.open,
  (isOpen) => {
    if (isOpen) note.value = ''
  },
)

function handleConfirm() {
  emit('confirm', note.value.trim() || null)
}
</script>

<template>
  <div v-if="open" class="dialog-backdrop" role="presentation" @click.self="emit('cancel')">
    <div
      class="dialog-card surface-card"
      role="dialog"
      aria-modal="true"
      aria-labelledby="confirm-dialog-title"
    >
      <h2 id="confirm-dialog-title" class="dialog-title">{{ title }}</h2>
      <p class="muted-text dialog-message">{{ message }}</p>

      <div v-if="showNoteField" class="field">
        <label for="confirm-dialog-note">{{ noteLabel }}</label>
        <input
          id="confirm-dialog-note"
          v-model="note"
          type="text"
          maxlength="240"
          placeholder="Tulis alasan singkat jika diperlukan"
        />
      </div>

      <div class="dialog-actions">
        <button class="btn btn-secondary" type="button" @click="emit('cancel')">
          {{ cancelLabel }}
        </button>
        <button
          class="btn"
          :class="destructive ? 'btn-danger' : 'btn-primary'"
          type="button"
          @click="handleConfirm"
        >
          {{ confirmLabel }}
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.dialog-backdrop {
  position: fixed;
  inset: 0;
  z-index: 50;
  display: grid;
  place-items: center;
  padding: var(--space-4);
  background-color: rgba(11, 11, 11, 0.55);
}

.dialog-card {
  width: 100%;
  max-width: 440px;
  display: grid;
  gap: var(--space-4);
}

.dialog-title {
  font-size: 1.2rem;
}

.dialog-message {
  font-size: 0.9375rem;
}

.dialog-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: var(--space-3);
}

.btn-danger {
  background-color: var(--color-error);
  color: var(--color-white);
  border-color: var(--color-error);
}
</style>
