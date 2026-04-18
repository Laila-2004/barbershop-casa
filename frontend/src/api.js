import axios from 'axios'

// En production, utilise VITE_API_URL (défini dans .env)
// En dev, le proxy Vite redirige /api → localhost:8000
const BASE = import.meta.env.VITE_API_URL || '/api'

const api = axios.create({ baseURL: BASE, timeout: 15000 })

export const fetchShops = (params) => api.get('/barbershops', { params })
export const fetchShop  = (id)     => api.get(`/barbershops/${id}`)
export const fetchMap   = (params) => api.get('/barbershops/map', { params })
export const fetchStats = ()       => api.get('/stats')
export const fetchQuartiers = ()   => api.get('/quartiers')
export const fetchLogs  = ()       => api.get('/logs')
export const triggerRescrape = ()  => api.post('/admin/rescrape')
export const scraperStatus = ()    => api.get('/admin/scraper-status')
export const exportCsvUrl = (params = {}) => {
  const qs = new URLSearchParams(params).toString()
  return `${BASE}/export/csv${qs ? '?' + qs : ''}`
}
