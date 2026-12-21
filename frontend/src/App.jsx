import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { ArrowLeft, Clapperboard, Film, Search, Trash2, Upload, X } from 'lucide-react'
import AccountDialog from './AccountDialog'
import DeleteVideoDialog from './DeleteVideoDialog'
import { errorMessage, getAccount, getPlaybackUrl, signOut, uploadVideo } from './api'
import { categories, demoVideos } from './catalog'
import { statusLabels, useLibrary } from './use-library'
import './App.css'

const catalogHref = '#catalog'
const demoHref = '#catalog/demo'
const localVideoId = 'local-file'

function watchHref(id) {
  return `#watch/${id}`
}

function catalogFor(video) {
  return video.serverId || video.id === localVideoId ? catalogHref : demoHref
}

function subscribeToLocation(callback) {
  window.addEventListener('hashchange', callback)
  return () => window.removeEventListener('hashchange', callback)
}

function getLocation() {
  return window.location.hash
}

function libraryVideo(video) {
  return {
    id: `owned-${video.id}`,
    serverId: video.id,
    title: video.filename,
    status: video.status,
    poster: video.has_thumbnail ? `/videos/${video.id}/thumbnail` : undefined,
  }
}

function VideoCard({ video, lazy = false }) {
  const [failedPoster, setFailedPoster] = useState(null)
  const showPoster = video.poster && video.poster !== failedPoster

  return (
    <a className="video-card" href={watchHref(video.id)}>
      <div className="thumbnail">
        {showPoster ? (
          <img
            src={video.poster}
            alt=""
            width="640"
            height="360"
            loading={lazy ? 'lazy' : 'eager'}
            onError={() => setFailedPoster(video.poster)}
          />
        ) : <Film className="thumbnail-placeholder" size={32} aria-hidden="true" />}
        {video.duration && <span className="duration">{video.duration}</span>}
      </div>
      <div className="video-info">
        <h2 className="video-title">{video.title}</h2>
        <p className="video-category" role={video.serverId ? 'status' : undefined}>
          {statusLabels[video.status] ?? video.category}
        </p>
      </div>
    </a>
  )
}

function PlaybackMessage({ children, onRetry, isError = false }) {
  return (
    <div className="player-error">
      <p role={isError ? 'alert' : 'status'}>{children}</p>
      {onRetry && <button className="text-button player-retry" type="button" onClick={onRetry}>Повторить загрузку видео</button>}
    </div>
  )
}

function Player({ source, poster, onRetry }) {
  const [failed, setFailed] = useState(false)
  if (failed) {
    return <PlaybackMessage onRetry={onRetry} isError>Браузер не смог воспроизвести это видео.</PlaybackMessage>
  }
  return (
    <video
      className="player"
      src={source}
      poster={poster}
      aria-labelledby="watch-title"
      controls
      playsInline
      preload="metadata"
      onError={() => setFailed(true)}
    />
  )
}

function SignedPlayer({ video, onSessionExpired }) {
  const [result, setResult] = useState(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    getPlaybackUrl(video.serverId, controller.signal).then(
      (url) => {
        if (!controller.signal.aborted) setResult({ url })
      },
      (error) => {
        if (controller.signal.aborted) return
        if (error.status === 401) onSessionExpired()
        else setResult({ error: errorMessage(error) })
      },
    )
    return () => controller.abort()
  }, [video.serverId, onSessionExpired, attempt])

  function retry() {
    setResult(null)
    setAttempt((value) => value + 1)
  }

  if (!result) return <PlaybackMessage>Загружаем видео…</PlaybackMessage>
  if (result.error) return <PlaybackMessage onRetry={retry} isError>{result.error}</PlaybackMessage>
  return <Player source={result.url} poster={video.poster} onRetry={retry} />
}

function WatchPage({ video, related, onCloseLocal, onDeleted, onSessionExpired }) {
  const titleRef = useRef(null)
  const [confirmingDeletion, setConfirmingDeletion] = useState(false)
  const isLocal = video.id === localVideoId

  useEffect(() => {
    titleRef.current.focus({ preventScroll: true })
  }, [])

  return (
    <div className="watch-page">
      <a className="back-link" href={catalogFor(video)}><ArrowLeft size={17} /> Все видео</a>
      <div className="watch-layout">
        <section className="watch-main" aria-labelledby="watch-title">
          {video.serverId
            ? video.status === 'processed'
              ? <SignedPlayer video={video} onSessionExpired={onSessionExpired} />
              : <PlaybackMessage isError={video.status === 'failed'}>{statusLabels[video.status]}</PlaybackMessage>
            : <Player source={video.url} poster={video.poster} />}
          <div className="watch-details">
            <div>
              <h1 id="watch-title" ref={titleRef} tabIndex={-1}>{video.title}</h1>
              <p>{isLocal ? 'Локальный файл' : video.serverId ? 'Мои видео' : `Деморолик · ${video.category}`}</p>
            </div>
            {isLocal && (
              <button className="icon-button close-file" type="button" aria-label="Закрыть файл" title="Закрыть файл" onClick={onCloseLocal}>
                <X size={20} />
              </button>
            )}
            {video.serverId && (
              <button className="text-button delete-video" type="button" onClick={() => setConfirmingDeletion(true)}>
                <Trash2 size={16} aria-hidden="true" /> Удалить видео
              </button>
            )}
          </div>
        </section>

        {related.length > 0 && (
          <aside className="watch-queue" aria-label="Ещё видео">
            <h2 className="queue-title">Ещё видео</h2>
            {related.map((item) => <VideoCard key={item.id} video={item} lazy />)}
          </aside>
        )}
      </div>
      {confirmingDeletion && (
        <DeleteVideoDialog
          video={video}
          onClose={() => setConfirmingDeletion(false)}
          onDeleted={onDeleted}
          onSessionExpired={onSessionExpired}
        />
      )}
    </div>
  )
}

export default function App() {
  const fileInput = useRef(null)
  const uploadInput = useRef(null)
  const searchInput = useRef(null)
  const hash = useSyncExternalStore(subscribeToLocation, getLocation)
  const [category, setCategory] = useState(categories[0])
  const [query, setQuery] = useState('')
  const [localVideo, setLocalVideo] = useState(null)
  const [account, setAccount] = useState(null)
  const [sessionLoading, setSessionLoading] = useState(true)
  const [accountOpen, setAccountOpen] = useState(false)
  const [signingOut, setSigningOut] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [notice, setNotice] = useState('')

  const expireSession = useCallback(() => {
    setAccount(null)
    setNotice('Сеанс закончился. Войдите снова.')
  }, [])
  const library = useLibrary(account?.id, expireSession)
  const ownedVideos = library.videos.map(libraryVideo)
  const ownCatalog = Boolean(account && hash !== demoHref)
  const selectedVideos = ownCatalog ? ownedVideos : demoVideos

  const activeVideo = hash === watchHref(localVideoId)
    ? localVideo
    : [...ownedVideos, ...demoVideos].find((video) => hash === watchHref(video.id))

  useEffect(() => {
    const controller = new AbortController()
    getAccount(controller.signal).then(
      (user) => {
        if (!controller.signal.aborted) setAccount(user)
      },
      () => {},
    ).finally(() => {
      if (!controller.signal.aborted) setSessionLoading(false)
    })
    return () => controller.abort()
  }, [])

  useEffect(() => {
    if (localVideo) return () => URL.revokeObjectURL(localVideo.url)
  }, [localVideo])

  useEffect(() => {
    window.scrollTo(0, 0)
  }, [hash])

  const searchTerm = query.trim().toLocaleLowerCase('ru')
  const visibleVideos = selectedVideos.filter((video) => (
    (ownCatalog || category === categories[0] || video.category === category)
    && `${video.title} ${video.category ?? ''}`.toLocaleLowerCase('ru').includes(searchTerm)
  ))

  function updateSearch(value) {
    setQuery(value)
    if (activeVideo) window.location.hash = catalogFor(activeVideo)
  }

  function chooseLocalFile(event) {
    const file = event.currentTarget.files[0]
    if (!file) return

    event.currentTarget.value = ''
    setLocalVideo({ id: localVideoId, title: file.name, url: URL.createObjectURL(file) })
    window.location.hash = watchHref(localVideoId)
  }

  function closeLocalVideo() {
    setLocalVideo(null)
    window.location.hash = catalogHref
  }

  function onSignedIn(user) {
    library.reset()
    setAccount(user)
    setAccountOpen(false)
    setQuery('')
    setNotice('')
    if (!hash.startsWith('#watch/owned-')) window.location.hash = catalogHref
  }

  async function logout() {
    setSigningOut(true)
    setNotice('')
    try {
      await signOut()
      library.reset()
      setAccount(null)
      setQuery('')
      window.location.hash = catalogHref
    } catch (error) {
      setNotice(errorMessage(error))
    } finally {
      setSigningOut(false)
    }
  }

  function openUpload() {
    if (account) uploadInput.current.click()
    else setAccountOpen(true)
  }

  function onDeleted(video) {
    library.removeVideo(video.serverId)
    if (getLocation() === watchHref(video.id)) {
      setQuery('')
      window.location.hash = catalogHref
    }
  }

  async function chooseUpload(event) {
    const file = event.currentTarget.files[0]
    if (!file || uploading) return

    event.currentTarget.value = ''
    setUploading(true)
    setNotice('')
    setQuery('')
    window.location.hash = catalogHref
    try {
      library.trackUpload(await uploadVideo(file))
    } catch (error) {
      if (error.status === 401) expireSession()
      else {
        setNotice(errorMessage(error))
        library.reload()
      }
    } finally {
      setUploading(false)
    }
  }

  return (
    <>
      <header className="masthead">
        <div className="shell masthead-inner">
          <a className="brand" href={catalogHref} onClick={() => {
            setCategory(categories[0])
            setQuery('')
          }}>
            <span className="brand-mark"><Clapperboard size={19} strokeWidth={2} /></span>
            Media Service
          </a>

          <form className="search" role="search" onSubmit={(event) => {
            event.preventDefault()
            if (activeVideo) window.location.hash = catalogFor(activeVideo)
          }}>
            <Search size={19} strokeWidth={1.8} />
            <input
              ref={searchInput}
              type="search"
              aria-label="Поиск видео"
              placeholder="Поиск видео"
              value={query}
              onChange={(event) => updateSearch(event.currentTarget.value)}
            />
            {query && (
              <button className="icon-button" type="button" aria-label="Очистить поиск" onClick={() => {
                updateSearch('')
                searchInput.current.focus()
              }}>
                <X size={17} />
              </button>
            )}
          </form>

          <div className="header-actions">
            {account ? (
              <button className="text-button" type="button" title={account.username} disabled={uploading || signingOut} onClick={logout}>Выйти</button>
            ) : (
              <button className="text-button" type="button" disabled={sessionLoading} onClick={() => setAccountOpen(true)}>Войти</button>
            )}
            <button className="open-button" type="button" disabled={uploading || signingOut || sessionLoading} onClick={openUpload}>
              <Upload size={17} strokeWidth={2} />
              {uploading ? 'Загрузка…' : 'Загрузить'}
            </button>
          </div>
          <input ref={fileInput} type="file" accept="video/*" onChange={chooseLocalFile} hidden />
          <input ref={uploadInput} type="file" accept="video/*" onChange={chooseUpload} hidden />
        </div>
      </header>

      <main className="shell">
        {notice && <p className="form-error page-notice" role="alert">{notice}</p>}
        {sessionLoading && !activeVideo ? (
          <p className="library-message" role="status">Загружаем данные…</p>
        ) : activeVideo ? (
          <WatchPage
            key={activeVideo.url ?? activeVideo.id}
            video={activeVideo}
            related={(activeVideo.serverId ? ownedVideos : demoVideos).filter(({ id }) => id !== activeVideo.id)}
            onCloseLocal={closeLocalVideo}
            onDeleted={onDeleted}
            onSessionExpired={expireSession}
          />
        ) : (
          <section className="catalog" aria-labelledby="catalog-title">
            <div className="catalog-heading">
              <h1 id="catalog-title">{ownCatalog ? 'Мои видео' : 'Видео'}</h1>
              <button className="text-button" type="button" onClick={() => fileInput.current.click()}>Открыть локально</button>
            </div>
            <div className="catalog-tools">
              {account && (
                <div className="filters library-filters" role="group" aria-label="Библиотека">
                  <button type="button" aria-pressed={ownCatalog} onClick={() => { window.location.hash = catalogHref }}>Мои видео</button>
                  <button type="button" aria-pressed={!ownCatalog} onClick={() => { window.location.hash = demoHref }}>Демокаталог</button>
                </div>
              )}
              {!ownCatalog && (
                <div className="filters category-filters" role="group" aria-label="Категории видео">
                  {categories.map((item) => (
                    <button key={item} type="button" aria-pressed={category === item} onClick={() => setCategory(item)}>
                      {item}
                    </button>
                  ))}
                </div>
              )}
            </div>
            {ownCatalog && library.error && (
              <div className="library-message">
                <p className="form-error" role="alert">{library.error}</p>
                <button className="text-button" type="button" onClick={library.reload}>Обновить список</button>
              </div>
            )}
            {visibleVideos.length > 0 ? (
              <div className="video-grid">
                {visibleVideos.map((video, index) => <VideoCard key={video.id} video={video} lazy={index > 2} />)}
              </div>
            ) : ownCatalog && !library.loaded ? (
              !library.error && <p className="library-message" role="status">Загружаем список…</p>
            ) : (
              <div className="empty-results">
                <p role="status">{ownCatalog && !ownedVideos.length ? 'Видео пока нет' : 'Видео не найдено'}</p>
                {(query || (!ownCatalog && category !== categories[0])) && (
                  <button type="button" onClick={() => {
                    setQuery('')
                    setCategory(categories[0])
                    searchInput.current.focus()
                  }}>Сбросить поиск и фильтр</button>
                )}
              </div>
            )}
          </section>
        )}
      </main>
      {accountOpen && <AccountDialog onClose={() => setAccountOpen(false)} onSignedIn={onSignedIn} />}
    </>
  )
}
