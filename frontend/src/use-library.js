import { useEffect, useRef, useState } from 'react'
import { errorMessage, getOwnedVideos } from './api'

export const statusLabels = {
  uploaded: 'В очереди',
  processing: 'Обрабатывается',
  processed: 'Готово',
  failed: 'Ошибка обработки',
}

const empty = { videos: [], error: '', loaded: false }

export function useLibrary(ownerId, onSessionExpired) {
  const [snapshot, setSnapshot] = useState(null)
  const [revision, setRevision] = useState(0)
  const activeRequest = useRef(null)
  const current = ownerId != null && snapshot?.ownerId === ownerId ? snapshot : empty

  useEffect(() => {
    if (ownerId == null) return

    const controller = new AbortController()
    activeRequest.current = controller
    let timer

    async function load() {
      try {
        const videos = await getOwnedVideos(controller.signal)
        if (controller.signal.aborted) return
        setSnapshot({ ownerId, videos, error: '', loaded: true })
        if (videos.some(({ status }) => status === 'uploaded' || status === 'processing')) {
          timer = setTimeout(load, 1800)
        }
      } catch (error) {
        if (controller.signal.aborted) return
        if (error.status === 401) {
          setSnapshot(null)
          onSessionExpired()
          return
        }
        setSnapshot((previous) => ({
          ...(previous?.ownerId === ownerId ? previous : empty),
          ownerId,
          error: errorMessage(error),
        }))
        timer = setTimeout(load, 5000)
      }
    }

    load()
    return () => {
      controller.abort()
      clearTimeout(timer)
      activeRequest.current = null
    }
  }, [ownerId, onSessionExpired, revision])

  function reload() {
    activeRequest.current?.abort()
    setRevision((value) => value + 1)
  }

  function trackUpload(video) {
    setSnapshot((previous) => ({
      ownerId,
      loaded: true,
      error: '',
      videos: [video, ...(previous?.ownerId === ownerId ? previous.videos : []).filter(({ id }) => id !== video.id)],
    }))
    reload()
  }

  function removeVideo(videoId) {
    setSnapshot((previous) => previous?.ownerId === ownerId ? {
      ...previous,
      videos: previous.videos.filter(({ id }) => id !== videoId),
    } : previous)
    reload()
  }

  function reset() {
    activeRequest.current?.abort()
    setSnapshot(null)
  }

  return { ...current, reload, trackUpload, removeVideo, reset }
}
