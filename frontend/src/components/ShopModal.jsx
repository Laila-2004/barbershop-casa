import React from 'react'

export default function ShopModal({ shop, onClose }) {
  if (!shop) return null

  const fields = [
    { label: 'Adresse',      value: shop.address },
    { label: 'Quartier',     value: shop.neighborhood },
    { label: 'Téléphone',    value: shop.phone,   href: `tel:${shop.phone}` },
    { label: 'Email',        value: shop.email,   href: `mailto:${shop.email}` },
    { label: 'Site web',     value: shop.website, href: shop.website, external: true },
    { label: 'Facebook',     value: shop.facebook ? 'Page Facebook' : '', href: shop.facebook, external: true },
    { label: 'Horaires',     value: shop.hours?.replace(/\|/g, ' · ') },
    { label: 'Services',     value: shop.services },
    { label: 'Fourchette',   value: shop.price_range },
    { label: 'Note',         value: shop.rating > 0 ? `★ ${shop.rating} (${shop.reviews_count} avis)` : null },
    { label: 'GPS',          value: shop.latitude ? `${shop.latitude.toFixed(5)}, ${shop.longitude.toFixed(5)}` : null },
    { label: 'Source',       value: shop.source },
  ]

  return (
    <div
      onClick={onClose}
      style={{
        position: 'fixed', inset: 0, zIndex: 1000,
        background: 'rgba(0,0,0,0.45)',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        padding: 20,
      }}
    >
      <div
        onClick={e => e.stopPropagation()}
        style={{
          background: 'var(--surface)',
          borderRadius: 'var(--radius-lg)',
          border: '0.5px solid var(--border)',
          maxWidth: 540, width: '100%',
          maxHeight: '80vh', overflowY: 'auto',
          padding: 24,
          boxShadow: '0 8px 32px rgba(0,0,0,0.18)',
        }}
      >
        {/* Header */}
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 16 }}>
          <div>
            <h2 style={{ fontSize: 18, fontWeight: 600, marginBottom: 4 }}>{shop.name}</h2>
            {shop.neighborhood && (
              <span style={{
                fontSize: 11, padding: '2px 8px',
                background: 'var(--accent-light)', color: 'var(--accent)',
                borderRadius: 20, fontWeight: 500,
              }}>
                {shop.neighborhood}
              </span>
            )}
          </div>
          <button onClick={onClose} style={{ fontSize: 18, padding: '2px 10px', lineHeight: 1.4 }}>×</button>
        </div>

        {/* Champs */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          {fields.filter(f => f.value).map(({ label, value, href, external }) => (
            <div key={label} style={{
              display: 'flex', gap: 12, fontSize: 13,
              paddingBottom: 10, borderBottom: '0.5px solid var(--border)',
            }}>
              <span style={{ minWidth: 90, color: 'var(--text-muted)', flexShrink: 0 }}>{label}</span>
              {href
                ? <a href={href} target={external ? '_blank' : undefined} rel="noopener noreferrer" style={{ color: 'var(--info)', wordBreak: 'break-all' }}>{value}</a>
                : <span style={{ color: 'var(--text)', wordBreak: 'break-word' }}>{value}</span>
              }
            </div>
          ))}
        </div>

        {/* Lien source */}
        {shop.url && (
          <div style={{ marginTop: 16, textAlign: 'center' }}>
            <a href={shop.url} target="_blank" rel="noopener noreferrer">
              <button className="primary" style={{ width: '100%' }}>
                Voir la fiche source ↗
              </button>
            </a>
          </div>
        )}
      </div>
    </div>
  )
}
