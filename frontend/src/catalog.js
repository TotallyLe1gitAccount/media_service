import roadCover from './assets/cover.webp'

const demoPath = `${import.meta.env.BASE_URL}demo/`

export const categories = ['Все видео', 'Путешествия', 'Город', 'Творчество', 'Природа']

export const demoVideos = [
  { id: 'volcanic-road', title: 'Дорога через вулканическую долину', category: 'Путешествия', seconds: 6, poster: roadCover },
  { id: 'night-train', title: 'Последний поезд в Токио', category: 'Город', seconds: 8 },
  { id: 'screen-print', title: 'Как печатают постеры', category: 'Творчество', seconds: 7 },
  { id: 'atlantic-coast', title: 'Там, где начинается море', category: 'Путешествия', seconds: 9 },
  { id: 'concrete-light', title: 'Бетон и свет', category: 'Город', seconds: 5 },
  { id: 'forest-path', title: 'Тихая сторона леса', category: 'Природа', seconds: 8 },
].map((video) => ({
  ...video,
  poster: video.poster ?? `${demoPath}${video.id}.webp`,
  url: `${demoPath}${video.id}.webm`,
  duration: `0:${String(video.seconds).padStart(2, '0')}`,
}))
