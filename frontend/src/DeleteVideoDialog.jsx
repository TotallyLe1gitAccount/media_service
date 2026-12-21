import { useEffect, useRef, useState } from 'react'
import { deleteVideo, errorMessage } from './api'

export default function DeleteVideoDialog({ video, onClose, onDeleted, onSessionExpired }) {
  const dialog = useRef(null)
  const cancel = useRef(null)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    const element = dialog.current
    element.showModal()
    cancel.current.focus()
    return () => element.close()
  }, [])

  async function confirm(event) {
    event.preventDefault()
    setPending(true)
    setError('')
    try {
      await deleteVideo(video.serverId)
    } catch (failure) {
      if (failure.status === 401) {
        onSessionExpired()
        return
      }
      if (failure.status !== 404) {
        setError(errorMessage(failure))
        setPending(false)
        return
      }
    }
    onDeleted(video)
  }

  return (
    <dialog
      ref={dialog}
      className="account-dialog"
      aria-labelledby="delete-title"
      aria-describedby="delete-description"
      onCancel={(event) => {
        event.preventDefault()
        if (!pending) onClose()
      }}
    >
      <div className="account-heading"><h2 id="delete-title">Удалить видео?</h2></div>
      <p className="delete-description" id="delete-description">
        «{video.title}» будет удалено без возможности восстановления.
      </p>
      {error && <p className="form-error" role="alert">{error}</p>}
      <form className="delete-actions" onSubmit={confirm}>
        <button ref={cancel} className="text-button" type="button" disabled={pending} onClick={onClose}>Отмена</button>
        <button className="open-button confirm-delete" type="submit" disabled={pending}>
          {pending ? 'Удаляем…' : 'Удалить'}
        </button>
      </form>
    </dialog>
  )
}
