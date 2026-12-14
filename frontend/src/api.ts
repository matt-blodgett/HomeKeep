export const TOKEN_STORAGE_KEY = 'homekeep.access_token'


export class ApiError extends Error {
  responseStatus: number
  responseBody: object | string | null = null
  errorMessage: string | null = null

  constructor(readonly response: Response) {
    super(`API request returned HTTP ${response.status}`)

    this.responseStatus = response.status

    response.text().then(text => {
      this.responseBody = text
      try {
        this.responseBody = JSON.parse(text)
      } catch {
        // Ignore JSON parse errors
      }
      if (
        typeof this.responseBody === 'object'
        && this.responseBody !== null
        && 'detail' in this.responseBody
        && typeof (this.responseBody as { detail: unknown }).detail === 'string'
      ) {
        this.errorMessage = (this.responseBody as { detail: string }).detail
      }
    }).catch(() => {
      this.responseBody = null
      this.errorMessage = null
    })
  }
}



export function localStorageSetToken(token: string): void {
  return window.localStorage.setItem(TOKEN_STORAGE_KEY, token)
}
export function localStorageGetToken(): string | null {
  return window.localStorage.getItem(TOKEN_STORAGE_KEY)
}
export function localStorageRemoveToken(): void {
  return window.localStorage.removeItem(TOKEN_STORAGE_KEY)
}



export interface ApiLoginRequestData {
  email: string
  password: string
}

export class ApiClient {
  headers: Headers
  token: string | null = null

  constructor() {
    this.headers = new Headers()
    this.headers.set('Content-Type', 'application/json')
    this.token = localStorageGetToken()
    this.setToken(this.token)
  }

  public isAuthenticated(): boolean {
    return this.token !== null
  }

  public async login(reqData: ApiLoginRequestData): Promise<null | string> {
    const response = await this.post('/api/auth/login', reqData)
    const result: unknown = await response.json()

    if (
      typeof result !== 'object'
      || result === null
      || !('token_type' in result)
      || result.token_type !== 'bearer'
      || !('access_token' in result)
      || typeof result.access_token !== 'string'
      || !result.access_token
    ) {
      return 'Unexpected sign-in response.'
    }

    localStorageSetToken(result.access_token)
    this.setToken(result.access_token)

    return null
  }
  public async logout(): Promise<Response> {
    const response = await this.post('/api/auth/logout')
    if (response.ok) {
      this.setToken(null)
      localStorageRemoveToken()
    }
    return response
  }

  public setToken(token: string | null) {
    this.token = token
    if (token) {
      this.headers.set('Authorization', `Bearer ${token}`)
    } else {
      this.headers.delete('Authorization')
    }
  }

  public async doFetch(path: string, options: RequestInit): Promise<Response> {
    const response = await fetch(path, options)
    if (!response.ok) {
      throw new ApiError(response)
    }
    return response
  }

  public async get(path: string, params: Record<string, string> = {}): Promise<Response> {
    const method = 'GET'
    const headers = this.headers
    const searchParams = new URLSearchParams(params)
    const url = searchParams ? `${path}?${searchParams}` : path

    const requestOptions: RequestInit = {
      method,
      headers
    }

    const response = await this.doFetch(url, requestOptions)
    return response
  }

  public async post(path: string, data?: object): Promise<Response> {
    const method = 'POST'
    const headers = this.headers
    const body = data ? JSON.stringify(data) : undefined

    const requestOptions: RequestInit = {
      method,
      headers,
      body
    }

    const response = await this.doFetch(path, requestOptions)
    return response
  }

  public async put(path: string, data?: object): Promise<Response> {
    const method = 'PUT'
    const headers = this.headers
    const body = data ? JSON.stringify(data) : undefined

    const requestOptions: RequestInit = {
      method,
      headers,
      body
    }

    const response = await this.doFetch(path, requestOptions)
    return response
  }

  public async patch(path: string, data?: object): Promise<Response> {
    const method = 'PATCH'
    const headers = this.headers
    const body = data ? JSON.stringify(data) : undefined

    const requestOptions: RequestInit = {
      method,
      headers,
      body
    }

    const response = await this.doFetch(path, requestOptions)
    return response
  }

  public async delete(path: string): Promise<Response> {
    const method = 'DELETE'
    const headers = this.headers

    const requestOptions: RequestInit = {
      method,
      headers
    }

    const response = await this.doFetch(path, requestOptions)
    return response
  }
}


export const apiClient = new ApiClient()
