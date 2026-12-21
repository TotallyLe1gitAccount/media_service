import { useEffect, useRef, useState } from 'react'
import { X } from 'lucide-react'
import { errorMessage, registerAccount, signIn } from './api'

export default function AccountDialog({ onClose, onSignedIn }) {
  const dialog = useRef(null)
  const [registering, setRegistering] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    const element = dialog.current
    element.showModal()
    return () => element.close()
  }, [])

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    const values = Object.fromEntries(new FormData(event.currentTarget))
    try {
      if (registering) {
        await registerAccount(values)
        setRegistering(false)
      }
      onSignedIn(await signIn(values))
    } catch (failure) {
      setError(errorMessage(failure))
      setBusy(false)
    }
  }

  return (
    <dialog ref={dialog} className="account-dialog" aria-labelledby="account-title" onCancel={(event) => {
      event.preventDefault()
      if (!busy) onClose()
    }}>
      <div className="account-heading">
        <h2 id="account-title">{registering ? 'Регистрация' : 'Вход'}</h2>
        <button className="icon-button" type="button" aria-label="Закрыть" disabled={busy} onClick={onClose}><X size={20} /></button>
      </div>
      <form className="account-form" onSubmit={submit}>
        {registering && <label>Имя<input name="username" autoComplete="username" required /></label>}
        <label>Почта<input name="email" type="email" autoComplete={registering ? 'email' : 'username'} required /></label>
        <label>Пароль<input name="password" type="password" autoComplete={registering ? 'new-password' : 'current-password'} required /></label>
        {error && <p className="form-error" role="alert">{error}</p>}
        <button className="open-button" type="submit" disabled={busy}>
          {busy ? 'Подождите…' : registering ? 'Создать аккаунт' : 'Войти'}
        </button>
      </form>
      <button className="text-button account-switch" type="button" disabled={busy} onClick={() => {
        setError('')
        setRegistering(!registering)
      }}>
        {registering ? 'Уже есть аккаунт? Войти' : 'Создать аккаунт'}
      </button>
    </dialog>
  )
}
