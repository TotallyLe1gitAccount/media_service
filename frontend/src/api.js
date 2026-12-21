export class ApiError extends Error {
  constructor(status, code) {
    super(code ?? `HTTP ${status}`)
    this.status = status
    this.code = code
  }
}

const messages = {
  invalid_credentials: 'Проверьте почту и пароль.',
  user_already_exists: 'Это имя или почта уже используются.',
  video_queue_unavailable: 'Очередь обработки недоступна. Проверьте список загрузок перед повтором.',
  video_not_found: 'Видео недоступно.',
  video_not_ready: 'Видео ещё не готово к просмотру.',
  unsupported_type: 'Кодек не поддерживается. Выберите MP4 с видеодорожкой H.264.',
  video_too_long: 'Выберите видео продолжительностью до 10 минут.',
  video_too_short: 'Видео не должно быть пустым.',
  invalid_content: 'Не удалось прочитать файл как видео. Выберите другой файл.',
  video_stream_not_found: 'В файле нет видеодорожки.',
  video_busy: 'Видео обрабатывается. Дождитесь окончания обработки и повторите удаление.',
  permissions_denied: 'Удалить видео может только его владелец.',
  legacy_video_requires_migration: 'Это видео можно удалить после переноса в хранилище.',
}

export function errorMessage(error) {
  if (messages[error.code]) return messages[error.code]
  if (error.status === 401) return 'Сеанс закончился. Войдите снова.'
  if (error.status === 429) return 'Слишком много запросов. Подождите немного и повторите попытку.'
  if (error.status === 413) return 'Размер файла превышает ограничение сервиса.'
  if ([400, 415, 422].includes(error.status)) return 'Проверьте данные или формат файла.'
  if (error.name === 'TimeoutError') return 'Сервер не ответил вовремя. Попробуйте ещё раз.'
  return 'Не удалось выполнить запрос. Попробуйте ещё раз.'
}

async function request(path, { json, signal, timeout = 15000, ...options } = {}) {
  const deadline = AbortSignal.timeout(timeout)
  const response = await fetch(path, {
    ...options,
    credentials: 'same-origin',
    cache: 'no-store',
    signal: signal ? AbortSignal.any([signal, deadline]) : deadline,
    ...(json && { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(json) }),
  })
  if (response.status === 204) return

  const isJson = response.headers.get('content-type')?.includes('application/json')
  const body = isJson ? await response.json() : null
  if (!response.ok || !isJson) throw new ApiError(response.status, body?.code)
  return body
}

let refreshing = null
let endingSession = false

function refreshSession() {
  refreshing ??= request('/auth/refresh', { method: 'POST' }).finally(() => { refreshing = null })
  return refreshing
}

async function sessionRequest(path, options) {
  try {
    return await request(path, options)
  } catch (error) {
    if (error.status !== 401 || endingSession || options?.signal?.aborted) throw error
  }
  await refreshSession()
  return request(path, options)
}

export function getAccount(signal) {
  return sessionRequest('/auth/me', { signal })
}

export function registerAccount(credentials) {
  return request('/auth/register', { method: 'POST', json: credentials })
}

export async function signIn({ email, password }) {
  await request('/auth/login', { method: 'POST', json: { email, password } })
  return request('/auth/me')
}

export async function signOut() {
  endingSession = true
  try {
    await refreshing?.catch(() => {})
    await request('/auth/logout', { method: 'POST' })
  } finally {
    endingSession = false
  }
}

export async function getOwnedVideos(signal) {
  const { data } = await sessionRequest('/videos/mine', { signal })
  return data
}

export async function uploadVideo(file) {
  const body = new FormData()
  body.append('file', file)
  const { data } = await sessionRequest('/videos/upload', { method: 'POST', body, timeout: 300000 })
  return data
}

export async function getPlaybackUrl(id, signal) {
  const { data } = await sessionRequest(`/videos/${id}/playback`, { signal })
  return data.url
}

export function deleteVideo(id) {
  return sessionRequest(`/videos/${id}`, { method: 'DELETE' })
}
