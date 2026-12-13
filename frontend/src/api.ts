export const tokenStorageKey = 'homekeep.access_token'

export class ApiError extends Error {
  constructor(readonly status: number) {
    super(`API request returned HTTP ${status}`)
  }
}

interface RequestOptions {
  method?: string
  body?: object
  session?: 'protected' | 'credentials' | 'logout'
}

export async function apiRequest(
  path: string,
  { method = 'GET', body, session = 'protected' }: RequestOptions = {},
): Promise<Response> {
  const token = window.localStorage.getItem(tokenStorageKey)
  const headers = new Headers()
  if (token) headers.set('Authorization', `Bearer ${token}`)
  if (body !== undefined) headers.set('Content-Type', 'application/json')
  const response = await fetch(path, { method, headers, body: JSON.stringify(body) })
  const sessionEnded = (session !== 'credentials' && response.status === 401)
    || (session === 'logout' && response.ok)
  if (token && sessionEnded && window.localStorage.getItem(tokenStorageKey) === token) {
    window.localStorage.removeItem(tokenStorageKey)
  }
  if (!response.ok) throw new ApiError(response.status)
  return response
}
