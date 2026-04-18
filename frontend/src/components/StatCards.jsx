import React from 'react'

const cards = [
  { key: 'total',       label: 'Salons collectés',    color: '#1d4a2e' },
  { key: 'with_phone',  label: 'Avec téléphone',       color: '#185fa5' },
  { key: 'with_gps',   label: 'Géolocalisés (GPS)',    color: '#0f6e56' },
  { key: 'with_rating',label: 'Avec note',             color: '#854f0b' },
]

export default function StatCards({ stats }) {
  if (!stats) return null
  return (
    <div style={{
      display: 'grid',
      gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))',
      gap: 10,
      marginBottom: 20,
    }}>
      {cards.map(({ key, label, color }) => (
        <div key={key} style={{
          background: 'var(--surface)',
          border: '0.5px solid var(--border)',
          borderRadius: 'var(--radius-lg)',
          padding: '14px 16px',
          borderTop: `3px solid ${color}`,
        }}>
          <div style={{ fontSize: 11, color: 'var(--text-muted)', marginBottom: 4 }}>
            {label}
          </div>
          <div style={{ fontSize: 24, fontWeight: 600, color }}>
            {(stats[key] || 0).toLocaleString('fr-FR')}
          </div>
          {key === 'total' && stats.avg_rating > 0 && (
            <div style={{ fontSize: 11, color: 'var(--text-hint)', marginTop: 2 }}>
              Note moy. ★ {stats.avg_rating}
            </div>
          )}
        </div>
      ))}
    </div>
  )
}
