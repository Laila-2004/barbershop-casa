import React, { useEffect, useState } from 'react'
import { MapContainer, TileLayer, Marker, Popup, useMap } from 'react-leaflet'
import L from 'leaflet'
import { fetchMap } from '../api'

// Corrige l'icône par défaut Leaflet (manquante avec Vite)
delete L.Icon.Default.prototype._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
})

// Icône verte pour les barbershops notés ≥ 4
const greenIcon = new L.Icon({
  iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-green.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
  iconSize: [25, 41], iconAnchor: [12, 41], popupAnchor: [1, -34],
})

function FitBounds({ shops }) {
  const map = useMap()
  useEffect(() => {
    if (shops.length > 0) {
      const bounds = shops
        .filter(s => s.latitude && s.longitude)
        .map(s => [s.latitude, s.longitude])
      if (bounds.length > 0) map.fitBounds(bounds, { padding: [30, 30] })
    }
  }, [shops, map])
  return null
}

export default function MapView({ filters }) {
  const [shops, setShops] = useState([])
  const [loading, setLoading] = useState(true)
  const [count, setCount] = useState(0)

  useEffect(() => {
    setLoading(true)
    const params = {}
    if (filters.neighborhood) params.neighborhood = filters.neighborhood
    if (filters.has_rating) params.has_rating = true
    fetchMap(params)
      .then(r => { setShops(r.data); setCount(r.data.length) })
      .catch(console.error)
      .finally(() => setLoading(false))
  }, [filters.neighborhood, filters.has_rating])

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 10 }}>
        <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>
          {loading ? 'Chargement…' : `${count} barbershops géolocalisés sur la carte`}
        </span>
        <div style={{ display: 'flex', gap: 8, fontSize: 11, color: 'var(--text-hint)' }}>
          <span>● Bleu = non noté</span>
          <span style={{ color: 'var(--success)' }}>● Vert = note ≥ 4</span>
        </div>
      </div>

      <MapContainer
        center={[33.5731, -7.5898]}  // Centre de Casablanca
        zoom={12}
        style={{ height: 500, width: '100%', borderRadius: 'var(--radius-lg)' }}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        {shops.map((shop, i) => (
          shop.latitude && shop.longitude && (
            <Marker
              key={shop.id || i}
              position={[shop.latitude, shop.longitude]}
              icon={shop.rating >= 4 ? greenIcon : undefined}
            >
              <Popup>
                <div style={{ minWidth: 180 }}>
                  <strong style={{ fontSize: 13 }}>{shop.name}</strong>
                  {shop.neighborhood && (
                    <div style={{ fontSize: 11, color: '#666', marginTop: 2 }}>{shop.neighborhood}</div>
                  )}
                  {shop.rating > 0 && (
                    <div style={{ fontSize: 12, color: '#ba7517', marginTop: 4 }}>
                      ★ {shop.rating.toFixed(1)} ({shop.reviews_count} avis)
                    </div>
                  )}
                  {shop.phone && (
                    <div style={{ marginTop: 6 }}>
                      <a href={`tel:${shop.phone}`} style={{ fontSize: 12, color: '#185fa5' }}>{shop.phone}</a>
                    </div>
                  )}
                  {shop.hours && (
                    <div style={{ fontSize: 11, color: '#666', marginTop: 4 }}>
                      {shop.hours.split('|')[0]}
                    </div>
                  )}
                </div>
              </Popup>
            </Marker>
          )
        ))}
        <FitBounds shops={shops} />
      </MapContainer>
    </div>
  )
}
