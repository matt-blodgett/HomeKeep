<script setup lang="ts">
import { nextTick, onMounted, ref, useTemplateRef } from 'vue'

import { apiRequest } from '../../api.ts'
import { formatTimestamp, isItem, itemsPath, maintenanceError, readRecord, readRecords } from './maintenance.ts'
import type { ItemInput, MaintenanceItem } from './maintenance.ts'
import MaintenanceHistory from './maintenance/MaintenanceHistory.vue'

const categories = ['Car', 'House', 'General', 'Garden', 'Appliances']
const frequencies = ['Daily', 'Weekly', 'Biweekly', 'Monthly', 'Quarterly', 'Yearly']

const items = ref<MaintenanceItem[]>([])
const selectedItem = ref<number>()
const draft = ref<ItemInput & { id?: number }>()
const loading = ref(true)
const loadFailed = ref(false)
const busy = ref(false)
const errorMessage = ref('')
const categoryInput = useTemplateRef<HTMLInputElement>('categoryInput')

async function loadItems() {
  loading.value = true
  loadFailed.value = false
  errorMessage.value = ''
  try {
    items.value = await readRecords(await apiRequest(itemsPath), isItem)
  } catch (error) {
    loadFailed.value = true
    errorMessage.value = maintenanceError(error, 'Could not load your maintenance items. Please try again.')
  } finally {
    loading.value = false
  }
}

async function editItem(item?: MaintenanceItem) {
  errorMessage.value = ''
  draft.value = item
    ? { id: item.id, category: item.category, description: item.description, frequency: item.frequency }
    : { category: '', description: '', frequency: '' }
  await nextTick()
  categoryInput.value?.focus()
}

async function saveItem() {
  if (!draft.value || busy.value) return
  const { id, ...body } = draft.value
  busy.value = true
  errorMessage.value = ''
  try {
    const response = id === undefined
      ? await apiRequest(itemsPath, { method: 'POST', body })
      : await apiRequest(`${itemsPath}/${id}`, { method: 'PUT', body })
    const saved = await readRecord(response, isItem)
    items.value = id === undefined
      ? [saved, ...items.value]
      : items.value.map((item) => item.id === id ? saved : item)
    draft.value = undefined
  } catch (error) {
    errorMessage.value = maintenanceError(error, 'Could not save the item. Check its fields and try again.')
  } finally {
    busy.value = false
  }
}

async function deleteItem(item: MaintenanceItem) {
  if (busy.value || !window.confirm('Delete this maintenance item and all of its logs?')) return
  busy.value = true
  errorMessage.value = ''
  try {
    await apiRequest(`${itemsPath}/${item.id}`, { method: 'DELETE' })
    items.value = items.value.filter((entry) => entry.id !== item.id)
    if (selectedItem.value === item.id) selectedItem.value = undefined
    if (draft.value?.id === item.id) draft.value = undefined
  } catch (error) {
    errorMessage.value = maintenanceError(error, 'Could not delete the item. Please try again.')
  } finally {
    busy.value = false
  }
}

onMounted(loadItems)
</script>

<template>
  <section class="maintenance" aria-labelledby="maintenance-title">
    <h3 id="maintenance-title">Maintenance Items</h3>
    <p v-if="errorMessage" role="alert">{{ errorMessage }}</p>
    <p v-if="loading" role="status">Loading maintenance items...</p>
    <button v-else-if="loadFailed" type="button" @click="loadItems">Try again</button>
    <template v-else>
      <button v-if="!draft" type="button" :disabled="busy" @click="editItem()">Add maintenance item</button>
      <form v-else @submit.prevent="saveItem">
        <fieldset :disabled="busy">
          <legend>{{ draft.id === undefined ? 'New maintenance item' : 'Edit maintenance item' }}</legend>
          <small id="item-options-hint">Choose a suggested category or frequency, or enter your own.</small>
          <label for="item-category">Category</label>
          <input id="item-category" ref="categoryInput" v-model.trim="draft.category" list="category-suggestions"
            aria-describedby="item-options-hint" required maxlength="80" />
          <datalist id="category-suggestions">
            <option v-for="category in categories" :key="category" :value="category" />
          </datalist>
          <label for="item-description">Description</label>
          <textarea id="item-description" v-model.trim="draft.description" rows="2" required maxlength="2000" />
          <label for="item-frequency">Frequency</label>
          <input id="item-frequency" v-model.trim="draft.frequency" list="frequency-suggestions"
            aria-describedby="item-options-hint" required maxlength="80" />
          <datalist id="frequency-suggestions">
            <option v-for="frequency in frequencies" :key="frequency" :value="frequency" />
          </datalist>
          <div class="actions">
            <button type="submit">Save item</button>
            <button type="button" class="secondary" @click="draft = undefined">Cancel</button>
          </div>
        </fieldset>
      </form>
      <p v-if="items.length === 0">No maintenance items yet.</p>
      <ul v-else class="items" role="list">
        <li v-for="item in items" :key="item.id">
          <article>
            <h4>{{ item.description }}</h4>
            <p>{{ item.category }} &middot; {{ item.frequency }}</p>
            <small>
              Created <time :datetime="item.created_at">{{ formatTimestamp(item.created_at) }}</time>
              &middot; Updated <time :datetime="item.updated_at">{{ formatTimestamp(item.updated_at) }}</time>
            </small>
            <div class="actions">
              <button type="button" class="secondary" :aria-expanded="selectedItem === item.id"
                @click="selectedItem = selectedItem === item.id ? undefined : item.id">
                {{ selectedItem === item.id ? 'Hide history' : 'View history' }}
              </button>
              <button type="button" class="secondary" :disabled="busy || !!draft" @click="editItem(item)">Edit item</button>
              <button type="button" class="secondary" :disabled="busy" @click="deleteItem(item)">Delete item</button>
            </div>
            <MaintenanceHistory v-if="selectedItem === item.id" :item-id="item.id" />
          </article>
        </li>
      </ul>
    </template>
  </section>
</template>

<style>
.maintenance {
  padding-bottom: 1rem;
  border-bottom: 1px solid #d5ded6;
}

.maintenance fieldset {
  display: grid;
  gap: 0.5rem;
  margin: 0;
  min-width: 0;
  border: 1px solid #d5ded6;
  border-radius: 0.5rem;
}

.maintenance :is(label, legend) {
  font-weight: 600;
}

.maintenance :is(input, textarea, button) {
  box-sizing: border-box;
  max-width: 100%;
  padding: 0.5rem 0.75rem;
  border: 1px solid #718477;
  border-radius: 0.375rem;
  font: inherit;
}

.maintenance button {
  color: white;
  background: #28553b;
  cursor: pointer;
}

.maintenance button.secondary {
  color: #28553b;
  background: white;
}

.maintenance button:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}

.maintenance .actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-top: 0.5rem;
}

.maintenance :is(ul, ol) {
  display: grid;
  gap: 0.75rem;
  list-style: none;
  padding: 0;
  margin-bottom: 0;
}

.maintenance .items > li,
.maintenance .history > ol > li {
  padding: 0.75rem;
  border: 1px solid #d5ded6;
  border-radius: 0.5rem;
  overflow-wrap: anywhere;
}

.maintenance :is(h4, .items p) {
  margin: 0 0 0.35rem;
}

.maintenance .history {
  margin-top: 1rem;
}

.maintenance :is(h4, .log-description) {
  white-space: pre-wrap;
}

.maintenance [role='alert'] {
  color: #9c2828;
}
</style>
