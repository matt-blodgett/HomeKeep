import { ApiError } from '../../api'
import { router } from '../../router'

export const itemsPath = '/api/maintenance-items'

interface RecordMetadata {
  id: number
  created_at: string
  updated_at: string
}

export interface ItemInput {
  category: string
  description: string
  frequency: string
}

export interface MaintenanceItem extends ItemInput, RecordMetadata {}

export interface MaintenanceLog extends RecordMetadata {
  item_id: number
  description: string
  completed_at: string
}

function isTimestamp(value: unknown): value is string {
  return typeof value === 'string' && Number.isFinite(Date.parse(value))
}

function hasMetadata(value: unknown): value is RecordMetadata & Record<string, unknown> {
  return typeof value === 'object' && value !== null
    && 'id' in value && Number.isSafeInteger(value.id)
    && 'created_at' in value && isTimestamp(value.created_at)
    && 'updated_at' in value && isTimestamp(value.updated_at)
}

export function isItem(value: unknown): value is MaintenanceItem {
  return hasMetadata(value) && typeof value.category === 'string'
    && typeof value.description === 'string' && typeof value.frequency === 'string'
}

export function isLog(value: unknown): value is MaintenanceLog {
  return hasMetadata(value) && Number.isSafeInteger(value.item_id)
    && typeof value.description === 'string' && isTimestamp(value.completed_at)
}

export async function readRecord<T>(response: Response, guard: (value: unknown) => value is T): Promise<T> {
  const value: unknown = await response.json()
  if (!guard(value)) throw new Error('Unexpected maintenance record')
  return value
}

export async function readRecords<T>(response: Response, guard: (value: unknown) => value is T): Promise<T[]> {
  const value: unknown = await response.json()
  if (!Array.isArray(value) || !value.every(guard)) throw new Error('Unexpected maintenance records')
  return value
}

export function formatTimestamp(value: string): string {
  return new Date(value).toLocaleString()
}

export function maintenanceError(error: unknown, message: string): string {
  if (error instanceof ApiError && error.status === 401) {
    if (router.currentRoute.value.name === 'app') {
      void router.replace({ name: 'login' }).catch((navigationError: unknown) => {
        console.error('HomeKeep sign-in redirect failed:', navigationError)
      })
    }
    return 'Your session ended. Sign in to continue.'
  }
  console.error('HomeKeep maintenance request failed:', error)
  if (error instanceof ApiError && error.status === 404) return 'This item or log no longer exists.'
  return message
}
