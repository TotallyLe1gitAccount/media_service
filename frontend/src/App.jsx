import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { ArrowLeft, Clapperboard, Plus, Search, X } from 'lucide-react'
import { categories, demoVideos } from './catalog'
import './App.css'

const catalogHref = '#catalog'
const localVideoId = 'local-file'

function watchHref(id) {
  return `#watch/${id}`
}

function subscribeToLocation(callback) {
  window.addEventListener('hashchange', callback)
  return () => window.removeEventListener('hashchange', callback)
}

function getLocation() {
  return window.location.hash
}

function VideoCard({ video, lazy = false }) {
  return (
    <a className="video-card" href={watchHref(video.id)}>
      <div className="thumbnail">
        <img src={video.poster} alt="" width="640" height="360" loading={lazy ? 'lazy' : 'eager'} />
        <span className="duration">{video.duration}</span>
      </div>
      <div className="video-info">
        <h2 className="video-title">{video.title}</h2>
        <p className="video-category">{video.category}</p>
      </div>
    </a>
  )
}

function WatchPage({ video, onCloseLocal }) {
  const titleRef = useRef(null)
  const [failed, setFailed] = useState(false)
  const isLocal = video.id === localVideoId

  useEffect(() => {
    titleRef.current.focus({ preventScroll: true })
  }, [])

  return (
    <div className="watch-page">
      <a className="back-link" href={catalogHref}><ArrowLeft size={17} /> Все видео</a>
      <div className="watch-layout">
        <section className="watch-main" aria-labelledby="watch-title">
          {failed ? (
            <p className="player-error" role="alert">Браузер не смог воспроизвести это видео.</p>
          ) : (
            <video
              className="player"
              src={video.url}
              poster={video.poster}
              aria-labelledby="watch-title"
              controls
              playsInline
              preload="metadata"
              onError={() => setFailed(true)}
            />
          )}
          <div className="watch-details">
            <div>
              <h1 id="watch-title" ref={titleRef} tabIndex={-1}>{video.title}</h1>
              <p>{isLocal ? 'Локальный файл' : `Деморолик · ${video.category}`}</p>
            </div>
            {isLocal && (
              <button className="icon-button close-file" type="button" aria-label="Закрыть файл" title="Закрыть файл" onClick={onCloseLocal}>
                <X size={20} />
              </button>
            )}
          </div>
        </section>

        <aside className="watch-queue" aria-label="Ещё видео">
          <h2 className="queue-title">Ещё видео</h2>
          {demoVideos.filter((item) => item.id !== video.id).map((item) => (
            <VideoCard key={item.id} video={item} lazy />
          ))}
        </aside>
      </div>
    </div>
  )
}

export default function App() {
  const fileInput = useRef(null)
  const searchInput = useRef(null)
  const hash = useSyncExternalStore(subscribeToLocation, getLocation)
  const [category, setCategory] = useState(categories[0])
  const [query, setQuery] = useState('')
  const [localVideo, setLocalVideo] = useState(null)

  const activeVideo = hash === watchHref(localVideoId)
    ? localVideo
    : demoVideos.find((video) => hash === watchHref(video.id))

  useEffect(() => {
    if (localVideo) return () => URL.revokeObjectURL(localVideo.url)
  }, [localVideo])

  useEffect(() => {
    window.scrollTo(0, 0)
  }, [hash])

  const searchTerm = query.trim().toLocaleLowerCase('ru')
  const visibleVideos = demoVideos.filter((video) => (
    (category === categories[0] || video.category === category)
    && `${video.title} ${video.category}`.toLocaleLowerCase('ru').includes(searchTerm)
  ))

  function updateSearch(value) {
    setQuery(value)
    if (activeVideo) window.location.hash = catalogHref
  }

  function chooseVideo(event) {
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
            if (activeVideo) window.location.hash = catalogHref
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

          <button className="open-button" type="button" onClick={() => fileInput.current.click()}>
            <Plus size={19} strokeWidth={2} />
            Открыть файл
          </button>
          <input ref={fileInput} type="file" accept="video/*" onChange={chooseVideo} hidden />
        </div>
      </header>

      <main className="shell">
        {activeVideo ? (
          <WatchPage key={activeVideo.url} video={activeVideo} onCloseLocal={closeLocalVideo} />
        ) : (
          <section className="catalog" aria-labelledby="catalog-title">
            <div className="catalog-heading">
              <h1 id="catalog-title">Видео</h1>
              <span>Демокаталог</span>
            </div>
            <div className="filters" role="group" aria-label="Категории видео">
              {categories.map((item) => (
                <button key={item} type="button" aria-pressed={category === item} onClick={() => setCategory(item)}>
                  {item}
                </button>
              ))}
            </div>
            {visibleVideos.length ? (
              <div className="video-grid">
                {visibleVideos.map((video, index) => <VideoCard key={video.id} video={video} lazy={index > 2} />)}
              </div>
            ) : (
              <div className="empty-results">
                <p role="status">Видео не найдено</p>
                <button type="button" onClick={() => {
                  setQuery('')
                  setCategory(categories[0])
                  searchInput.current.focus()
                }}>
                  Сбросить поиск и фильтр
                </button>
              </div>
            )}
          </section>
        )}
      </main>
    </>
  )
}