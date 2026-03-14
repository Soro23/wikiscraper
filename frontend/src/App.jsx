import { useState, useEffect, useRef } from 'react'
import axios from 'axios'

const API = ''

function App() {
  const [url, setUrl] = useState('')
  const [maxPages, setMaxPages] = useState(50)
  const [translate, setTranslate] = useState(true)
  const [sessionId, setSessionId] = useState(null)
  const [progress, setProgress] = useState(null)
  const [pages, setPages] = useState([])
  const [selectedPage, setSelectedPage] = useState(null)
  const [loading, setLoading] = useState(false)
  const [activeTab, setActiveTab] = useState('scraper')
  const [searchQuery, setSearchQuery] = useState('')
  const intervalRef = useRef(null)

  useEffect(() => {
    fetchPages()
  }, [])

  useEffect(() => {
    if (sessionId && progress?.status !== 'completed' && progress?.status !== 'error') {
      intervalRef.current = setInterval(async () => {
        try {
          const res = await axios.get(`${API}/api/progress/${sessionId}`)
          setProgress(res.data)
          if (res.data.status === 'scraping' || res.data.status === 'translating') {
            fetchPages()
          }
          if (res.data.status === 'completed' || res.data.status === 'error') {
            clearInterval(intervalRef.current)
            fetchPages()
            setLoading(false)
          }
        } catch (err) {
          console.error(err)
        }
      }, 1500)
      return () => clearInterval(intervalRef.current)
    }
  }, [sessionId, progress?.status])

  const fetchPages = async () => {
    try {
      const res = await axios.get(`${API}/api/pages`)
      setPages(res.data)
    } catch (err) {
      console.error(err)
    }
  }

  const startScraping = async (e) => {
    e.preventDefault()
    const trimmed = url.trim()
    if (!trimmed) return

    // Auto-prefix Wikipedia URLs if user types a topic instead of a full URL
    const finalUrl = trimmed.startsWith('http') ? trimmed : `https://en.wikipedia.org/wiki/${trimmed.replace(/ /g, '_')}`

    setLoading(true)
    setProgress({ status: 'starting', percentage: 0, current_page: 'Iniciando…' })

    try {
      const res = await axios.post(`${API}/api/scrape`, {
        url: finalUrl,
        max_pages: maxPages,
        translate
      })
      setSessionId(res.data.session_id)
    } catch (err) {
      console.error(err)
      setLoading(false)
      setProgress(null)
    }
  }

  const handleExport = async () => {
    try {
      const res = await axios.get(`${API}/api/export`)
      const blob = new Blob([JSON.stringify(res.data, null, 2)], { type: 'application/json' })
      const link = document.createElement('a')
      link.href = URL.createObjectURL(blob)
      link.download = 'wikiscraper_export.json'
      link.click()
    } catch (err) {
      console.error('Export error:', err)
    }
  }

  const handleClear = async () => {
    if (!window.confirm('¿Eliminar todas las páginas extraídas de la base de datos?')) return
    try {
      await axios.delete(`${API}/api/pages`)
      setPages([])
      setProgress(null)
      setSessionId(null)
    } catch (err) {
      console.error(err)
    }
  }

  const statusLabel = () => {
    if (!progress) return ''
    switch (progress.status) {
      case 'starting':    return 'Iniciando…'
      case 'discovering': return `Fase 1/3 — Descubriendo todos los enlaces (${progress.links_found || 0} encontrados)`
      case 'scraping':    return `Fase 2/3 — Extrayendo contenido de ${progress.total_pages || 0} páginas`
      case 'translating': return `Fase 3/3 — Traduciendo al español`
      case 'completed':   return 'Completado'
      case 'error':       return 'Error'
      default:            return progress.status
    }
  }

  const isRunning = loading && progress?.status !== 'completed' && progress?.status !== 'error'

  const filteredPages = pages.filter(p =>
    !searchQuery || p.title?.toLowerCase().includes(searchQuery.toLowerCase())
  )

  return (
    <div className="app">
      <header>
        <div className="header-inner">
          <div className="header-logo">
            <svg width="32" height="32" viewBox="0 0 32 32" fill="none">
              <circle cx="16" cy="16" r="14" stroke="white" strokeWidth="2"/>
              <path d="M8 16 Q12 8 16 16 Q20 24 24 16" stroke="white" strokeWidth="2" fill="none" strokeLinecap="round"/>
              <circle cx="16" cy="16" r="3" fill="white"/>
            </svg>
            <h1>WikiScraper</h1>
          </div>
          <p>Extrae y traduce páginas Wiki al español · Exporta a base de datos NoSQL</p>
        </div>
      </header>

      <nav className="tabs">
        <button className={activeTab === 'scraper' ? 'tab active' : 'tab'} onClick={() => setActiveTab('scraper')}>
          Extractor
        </button>
        <button className={activeTab === 'pages' ? 'tab active' : 'tab'} onClick={() => setActiveTab('pages')}>
          Páginas ({pages.length})
        </button>
      </nav>

      <main className="container">

        {/* ── SCRAPER TAB ── */}
        {activeTab === 'scraper' && (
          <>
            <section className="card">
              <h2 className="section-title">Nueva extracción</h2>
              <form className="scrape-form" onSubmit={startScraping}>
                <label className="field-label">URL de la wiki (o nombre de artículo de Wikipedia)</label>
                <input
                  type="text"
                  className="input-url"
                  placeholder="https://en.wikipedia.org/wiki/Python_(programming_language)"
                  value={url}
                  onChange={e => setUrl(e.target.value)}
                  disabled={isRunning}
                />

                <div className="form-row">
                  <div className="field">
                    <label className="field-label">Máximo de páginas</label>
                    <input
                      type="number"
                      value={maxPages}
                      onChange={e => setMaxPages(Math.max(1, Math.min(500, parseInt(e.target.value) || 50)))}
                      min={1} max={500}
                      disabled={isRunning}
                    />
                  </div>
                  <div className="field toggle-field">
                    <label className="field-label">Traducir al español</label>
                    <button
                      type="button"
                      className={`toggle ${translate ? 'on' : 'off'}`}
                      onClick={() => setTranslate(v => !v)}
                      disabled={isRunning}
                    >
                      {translate ? 'Sí' : 'No'}
                    </button>
                  </div>
                </div>

                <button className="btn-primary" type="submit" disabled={isRunning || !url.trim()}>
                  {isRunning ? 'Extrayendo…' : 'Iniciar extracción'}
                </button>
              </form>
            </section>

            {/* Progress */}
            {progress && (
              <section className="card progress-section">
                <div className="progress-header">
                  <h2>{statusLabel()}</h2>
                  <span className={`status-badge status-${progress.status}`}>
                    {progress.status}
                  </span>
                </div>

                <div className="progress-bar-wrap">
                  <div
                    className="progress-bar-fill"
                    style={{ width: `${progress.percentage || 0}%` }}
                  />
                </div>
                <div className="progress-pct">{Math.round(progress.percentage || 0)}%</div>

                <div className="stats-grid">
                  <div className="stat-box">
                    <span className="stat-num">{progress.total_pages || maxPages}</span>
                    <span className="stat-lbl">Objetivo</span>
                  </div>
                  <div className="stat-box">
                    <span className="stat-num">{progress.scraped_pages || 0}</span>
                    <span className="stat-lbl">Extraídas</span>
                  </div>
                  <div className="stat-box">
                    <span className="stat-num">{progress.translated_pages || 0}</span>
                    <span className="stat-lbl">Traducidas</span>
                  </div>
                </div>

                {progress.current_page && (
                  <div className="current-page-box">
                    <span className="current-page-lbl">Página actual:</span>
                    <span className="current-page-title">{progress.current_page}</span>
                    {progress.current_url && progress.current_url !== '' && (
                      <a
                        href={progress.current_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="current-page-link"
                      >
                        ↗ Ver fuente
                      </a>
                    )}
                  </div>
                )}

                {progress.error && (
                  <div className="error-box">{progress.error}</div>
                )}
              </section>
            )}
          </>
        )}

        {/* ── PAGES TAB ── */}
        {activeTab === 'pages' && (
          <>
            <div className="pages-toolbar">
              <input
                className="search-input"
                type="text"
                placeholder="Buscar por título…"
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
              />
              <button className="btn-export" onClick={handleExport} disabled={pages.length === 0}>
                Exportar JSON
              </button>
              <button className="btn-clear" onClick={handleClear} disabled={pages.length === 0}>
                Limpiar BD
              </button>
            </div>

            {filteredPages.length === 0 ? (
              <p className="empty-msg">
                {pages.length === 0
                  ? 'Aún no hay páginas. Inicia una extracción.'
                  : 'No hay resultados para esa búsqueda.'}
              </p>
            ) : (
              <div className="pages-grid">
                {filteredPages.map((page, idx) => (
                  <div key={idx} className="page-card" onClick={() => setSelectedPage(page)}>
                    <h3 className="page-title">{page.title || '(Sin título)'}</h3>
                    <p className="page-snippet">{page.content?.substring(0, 120)}…</p>
                    <div className="tags">
                      {page.categories?.slice(0, 3).map((cat, i) => (
                        <span key={i} className="tag">{cat}</span>
                      ))}
                      {page.translated && (
                        <span className="tag tag-translated">Traducido</span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </main>

      {/* ── MODAL ── */}
      {selectedPage && (
        <div className="modal-backdrop" onClick={() => setSelectedPage(null)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <h2>{selectedPage.title}</h2>
              <button className="modal-close" onClick={() => setSelectedPage(null)}>×</button>
            </div>
            <div className="modal-meta">
              <a href={selectedPage.url} target="_blank" rel="noopener noreferrer" className="modal-url">
                {selectedPage.url}
              </a>
              <div className="tags" style={{marginTop: '10px'}}>
                {selectedPage.categories?.map((cat, i) => (
                  <span key={i} className="tag">{cat}</span>
                ))}
                {selectedPage.translated && <span className="tag tag-translated">Traducido al español</span>}
              </div>
            </div>
            <hr className="modal-divider"/>
            <div className="modal-body">{selectedPage.content}</div>
          </div>
        </div>
      )}
    </div>
  )
}

export default App
