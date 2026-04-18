import React, { useEffect, useState } from 'react'
import { fetchLogs, triggerRescrape, scraperStatus, exportCsvUrl } from '../api'

export default function Header({ lastUpdate, total }) {
  const [scraping, setScraping] = useState(false)
  const [statusMsg, setStatusMsg] = useState('')

  // Polling du statut scraper toutes les 5s si en cours
  useEffect(() => {
    if (!scraping) return
    const interval = setInterval(async () => {
      try {
        const r = await scraperStatus()
        if (!r.data.running) {
          setScraping(false)
          setStatusMsg('Scraping terminé ! Rechargez la page.')
          clearInterval(interval)
        } else {
          setStatusMsg(`Scraping en cours… ${r.data.elapsed_seconds}s`)
        }
      } catch { clearInterval(interval) }
    }, 5000)
    return () => clearInterval(interval)
  }, [scraping])

  const handleRescrape = async () => {
    if (!confirm('Lancer un nouveau scraping ? Cela peut prendre 10 à 30 minutes.')) return
    try {
      await triggerRescrape()
      setScraping(true)
      setStatusMsg('Scraping démarré en arrière-plan…')
    } catch (e) {
      setStatusMsg('Erreur : ' + (e.response?.data?.detail || e.message))
    }
  }

  return (
    <header style={{
      background: 'var(--surface)',
      borderBottom: '0.5px solid var(--border)',
      padding: '0 24px',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      height: 56,
      position: 'sticky',
      top: 0,
      zIndex: 100,
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
        {/* Logo/titre */}
        <div style={{
          width: 32, height: 32, borderRadius: 8,
          background: 'var(--accent)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          color: '#fff', fontSize: 16, fontWeight: 700,
        }}>B</div>
        <div>
          <div style={{ fontWeight: 600, fontSize: 14 }}>Barbershops Casablanca</div>
          {lastUpdate && (
            <div style={{ fontSize: 11, color: 'var(--text-hint)' }}>
              {total?.toLocaleString('fr-FR')} salons · Mis à jour {lastUpdate}
            </div>
          )}
        </div>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
        {statusMsg && (
          <span style={{
            fontSize: 11, padding: '3px 10px',
            background: scraping ? 'var(--accent-light)' : '#e8f5e9',
            color: scraping ? 'var(--accent)' : 'var(--success)',
            borderRadius: 20,
          }}>
            {statusMsg}
          </span>
        )}
        <a href={exportCsvUrl()} download>
          <button style={{ fontSize: 12 }}>Exporter CSV ↓</button>
        </a>
        <button
          className="primary"
          onClick={handleRescrape}
          disabled={scraping}
          style={{ fontSize: 12, opacity: scraping ? 0.6 : 1 }}
        >
          {scraping ? 'Scraping…' : 'Relancer le scraping'}
        </button>
      </div>
    </header>
  )
}
