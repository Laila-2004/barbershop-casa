import React, { useState, useEffect, useCallback } from 'react'
import Header from './components/Header'
import StatCards from './components/StatCards'
import Filters from './components/Filters'
import ShopTable from './components/ShopTable'
import MapView from './components/MapView'
import StatsView from './components/StatsView'
import ShopModal from './components/ShopModal'
import { fetchShops, fetchStats, fetchQuartiers, fetchLogs } from './api'

const TABS = [
  { id: 'table', label: 'Tableau' },
  { id: 'map',   label: 'Carte' },
  { id: 'stats', label: 'Statistiques' },
]

export default function App() {
  const [activeTab, setActiveTab] = useState('table')
  const [stats, setStats]         = useState(null)
  const [quartiers, setQuartiers] = useState([])
  const [shops, setShops]         = useState([])
  const [pagination, setPagination] = useState({ total: 0, page: 1, pages: 1, limit: 50 })
  const [loading, setLoading]     = useState(false)
  const [selectedShop, setSelectedShop] = useState(null)
  const [lastUpdate, setLastUpdate] = useState('')
  const [filters, setFilters]     = useState({ page: 1, limit: 50, sort_by: 'rating' })

  // Charger stats et quartiers au démarrage
  useEffect(() => {
    fetchStats()
      .then(r => setStats(r.data))
      .catch(err => console.error('Stats:', err))

    fetchQuartiers()
      .then(r => setQuartiers(r.data))
      .catch(err => console.error('Quartiers:', err))

    fetchLogs()
      .then(r => {
        if (r.data.length > 0) {
          const d = new Date(r.data[0].ran_at)
          setLastUpdate(d.toLocaleDateString('fr-FR', {
            day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit'
          }))
        }
      })
      .catch(() => {})
  }, [])

  // Charger les barbershops quand les filtres changent
  const loadShops = useCallback(() => {
    setLoading(true)
    // Nettoyer les params undefined
    const params = Object.fromEntries(
      Object.entries(filters).filter(([, v]) => v !== undefined && v !== '' && v !== false)
    )
    fetchShops(params)
      .then(r => {
        setShops(r.data.data)
        setPagination({
          total: r.data.total,
          page:  r.data.page,
          pages: r.data.pages,
          limit: r.data.limit,
        })
      })
      .catch(err => {
        console.error('Shops:', err)
        setShops([])
      })
      .finally(() => setLoading(false))
  }, [filters])

  useEffect(() => {
    if (activeTab === 'table') loadShops()
  }, [filters, activeTab, loadShops])

  const handleFiltersChange = (newFilters) => setFilters(newFilters)
  const handlePageChange    = (p) => setFilters(f => ({ ...f, page: p }))

  // Sources uniques pour le filtre
  const sources = stats?.sources || []

  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg)' }}>
      <Header
        lastUpdate={lastUpdate}
        total={stats?.total}
      />

      <main style={{ maxWidth: 1200, margin: '0 auto', padding: '20px 24px' }}>

        {/* Cartes de stats */}
        <StatCards stats={stats} />

        {/* Onglets */}
        <div style={{
          display: 'flex', gap: 4, marginBottom: 16,
          borderBottom: '0.5px solid var(--border)',
          paddingBottom: 0,
        }}>
          {TABS.map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              style={{
                padding: '8px 18px',
                border: 'none',
                borderRadius: '8px 8px 0 0',
                background: activeTab === tab.id ? 'var(--surface)' : 'transparent',
                color: activeTab === tab.id ? 'var(--accent)' : 'var(--text-muted)',
                fontWeight: activeTab === tab.id ? 600 : 400,
                borderBottom: activeTab === tab.id ? '2px solid var(--accent)' : 'none',
                fontSize: 13,
              }}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Vue Tableau */}
        {activeTab === 'table' && (
          <>
            <Filters
              filters={filters}
              onChange={handleFiltersChange}
              quartiers={quartiers}
              sources={sources}
            />
            {loading ? (
              <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-muted)' }}>
                Chargement…
              </div>
            ) : (
              <ShopTable
                shops={shops}
                total={pagination.total}
                page={pagination.page}
                pages={pagination.pages}
                limit={pagination.limit}
                onPageChange={handlePageChange}
                onSelect={setSelectedShop}
              />
            )}
          </>
        )}

        {/* Vue Carte */}
        {activeTab === 'map' && (
          <MapView filters={filters} />
        )}

        {/* Vue Statistiques */}
        {activeTab === 'stats' && (
          <StatsView stats={stats} />
        )}

      </main>

      {/* Modal détail */}
      {selectedShop && (
        <ShopModal shop={selectedShop} onClose={() => setSelectedShop(null)} />
      )}
    </div>
  )
}
