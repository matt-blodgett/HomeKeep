<script setup lang="ts">
import { nextTick, onMounted, ref, useTemplateRef } from 'vue'

import { apiRequest } from '../../api'
import { formatTimestamp, isLog, itemsPath, maintenanceError, readRecord, readRecords } from './maintenance'
import type { MaintenanceLog } from './maintenance'

const props = defineProps<{ itemId: number }>()
const logsPath = `${itemsPath}/${props.itemId}/logs`
const logs = ref<MaintenanceLog[]>([])
const draft = ref<{ description: string; completion: string; original?: MaintenanceLog }>()
const loading = ref(true)
const loadFailed = ref(false)
const busy = ref(false)
const errorMessage = ref('')
const descriptionInput = useTemplateRef<HTMLTextAreaElement>('descriptionInput')

function localInputTime(date: Date): string {
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60_000)
  return local.toISOString().slice(0, 16)
}

async function loadLogs() {
  loading.value = true
  loadFailed.value = false
  errorMessage.value = ''
  try {
    logs.value = await readRecords(await apiRequest(logsPath), isLog)
  } catch (error) {
    loadFailed.value = true
    errorMessage.value = maintenanceError(error, 'Could not load the log history. Please try again.')
  } finally {
    loading.value = false
  }
}

async function editLog(original?: MaintenanceLog) {
  errorMessage.value = ''
  draft.value = {
    description: original?.description ?? '',
    completion: localInputTime(original ? new Date(original.completed_at) : new Date()),
    original,
  }
  await nextTick()
  descriptionInput.value?.focus()
}

async function saveLog() {
  if (!draft.value || busy.value) return
  const { description, completion, original } = draft.value
  const date = new Date(completion)
  const unchanged = original && completion === localInputTime(new Date(original.completed_at))
  if (!unchanged && (!Number.isFinite(date.getTime()) || localInputTime(date) !== completion)) {
    errorMessage.value = 'Enter a valid completion date and time in your local timezone.'
    return
  }

  busy.value = true
  errorMessage.value = ''
  const body = { description, completed_at: unchanged ? original.completed_at : date.toISOString() }
  try {
    const response = original
      ? await apiRequest(`${logsPath}/${original.id}`, { method: 'PUT', body })
      : await apiRequest(logsPath, { method: 'POST', body })
    const saved = await readRecord(response, isLog)
    logs.value = [saved, ...logs.value.filter((log) => log.id !== saved.id)].sort(
      (a, b) => Date.parse(b.completed_at) - Date.parse(a.completed_at) || b.id - a.id,
    )
    draft.value = undefined
  } catch (error) {
    errorMessage.value = maintenanceError(error, 'Could not save the log. Check its fields and try again.')
  } finally {
    busy.value = false
  }
}

async function deleteLog(log: MaintenanceLog) {
  if (busy.value || !window.confirm('Delete this maintenance log?')) return
  busy.value = true
  errorMessage.value = ''
  try {
    await apiRequest(`${logsPath}/${log.id}`, { method: 'DELETE' })
    logs.value = logs.value.filter((entry) => entry.id !== log.id)
    if (draft.value?.original?.id === log.id) draft.value = undefined
  } catch (error) {
    errorMessage.value = maintenanceError(error, 'Could not delete the log. Please try again.')
  } finally {
    busy.value = false
  }
}

onMounted(loadLogs)
</script>

<template>
  <section class="history" aria-labelledby="history-title">
    <h5 id="history-title">Log history</h5>
    <p v-if="errorMessage" role="alert">{{ errorMessage }}</p>
    <p v-if="loading" role="status">Loading log history...</p>
    <button v-else-if="loadFailed" type="button" @click="loadLogs">Try again</button>
    <template v-else>
      <button v-if="!draft" type="button" :disabled="busy" @click="editLog()">Log completion</button>
      <form v-else @submit.prevent="saveLog">
        <fieldset :disabled="busy">
          <legend>{{ draft.original ? 'Edit maintenance log' : 'New maintenance log' }}</legend>
          <label for="log-description">Log description</label>
          <textarea id="log-description" ref="descriptionInput" v-model.trim="draft.description"
            rows="2" required maxlength="2000" />
          <label for="log-completion">Completed at (local time)</label>
          <input id="log-completion" v-model="draft.completion" type="datetime-local" required />
          <div class="actions">
            <button type="submit">Save log</button>
            <button type="button" class="secondary" @click="draft = undefined">Cancel</button>
          </div>
        </fieldset>
      </form>
      <p v-if="logs.length === 0">No completions logged yet.</p>
      <ol v-else role="list">
        <li v-for="log in logs" :key="log.id">
          <p class="log-description">{{ log.description }}</p>
          <p>Completed <time :datetime="log.completed_at">{{ formatTimestamp(log.completed_at) }}</time></p>
          <small>
            Created <time :datetime="log.created_at">{{ formatTimestamp(log.created_at) }}</time>
            &middot; Updated <time :datetime="log.updated_at">{{ formatTimestamp(log.updated_at) }}</time>
          </small>
          <div class="actions">
            <button type="button" class="secondary" :disabled="busy || !!draft" @click="editLog(log)">Edit log</button>
            <button type="button" class="secondary" :disabled="busy" @click="deleteLog(log)">Delete log</button>
          </div>
        </li>
      </ol>
    </template>
  </section>
</template>
