<script setup>
import { computed } from 'vue'
import { formatIdr } from '../../utils/format'

const props = defineProps({
  amount: {
    type: [Number, String],
    default: null,
  },
  suffix: {
    type: String,
    default: '',
  },
})

const formatted = computed(() => formatIdr(props.amount))
</script>

<template>
  <span class="price-text">{{ formatted }}<template v-if="suffix && formatted !== '—'"> {{ suffix }}</template></span>
</template>

<style scoped>
.price-text {
  font-variant-numeric: tabular-nums;
  font-weight: 600;
}
</style>
