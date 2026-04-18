import React from 'react'

const SOURCE_COLORS = {
  'yelo.ma': '#1d4a2e',
  'telecontact.ma': '#185fa5',
  'meilleurcoiffeur.com': '#854f0b',
  'city-info.ma': '#5f3e8a',
  'OpenStreetMap': '#0f6e56',
}

function Stars({ rating }) {
  if (!rating) return <span style={{ color: 'var(--text-hint)' }}>—</span>
  return (
    <span style={{ color: '#ba7517', fontWeight: 500, fontSize: 12 }}>
      ★ {rating.toFixed(1)}
    </span>
  )
}

export default function ShopTable({ shops, total, page, pages, limit, onPageChange, onSelect }) {
  if (!shops.length) {
    return (
      <div style={{
        textAlign: 'center', padding: '40px 20px',
        color: 'var(--text-muted)', fontSize: 13,
        background: 'var(--surface)', borderRadius: 'var(--radius-lg)',
        border: '0.5px solid var(--border)',
      }}>
        Aucun résultat trouvé. Modifiez les filtres.
      </div>
    )
  }

  return (
    <div style={{ background: 'var(--surface)', borderRadius: 'var(--radius-lg)', border: '0.5px solid var(--border)', overflow: 'hidden' }}>
      <div style={{ overflowX: 'auto' }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
          <thead>
            <tr style={{ borderBottom: '0.5px solid var(--border)' }}>
              {['Nom', 'Quartier', 'Téléphone', 'Note', 'Avis', 'Source'].map(h => (
                <th key={h} style={{
                  textAlign: 'left', padding: '10px 14px',
                  fontSize: 11, fontWeight: 500,
                  color: 'var(--text-muted)',
                  whiteSpace: 'nowrap',
                  background: 'var(--surface2)',
                }}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {shops.map((shop, i) => (
              <tr
                key={shop.id || i}
                onClick={() => onSelect(shop)}
                style={{
                  borderBottom: '0.5px solid var(--border)',
                  cursor: 'pointer',
                  transition: 'background 0.1s',
                }}
                onMouseEnter={e => e.currentTarget.style.background = 'var(--surface2)'}
                onMouseLeave={e => e.currentTarget.style.background = 'transparent'}
              >
                <td style={{ padding: '9px 14px', fontWeight: 500, maxWidth: 200, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {shop.name}
                </td>
                <td style={{ padding: '9px 8px', whiteSpace: 'nowrap' }}>
                  {shop.neighborhood ? (
                    <span style={{
                      fontSize: 11, padding: '2px 8px',
                      background: 'var(--accent-light)', color: 'var(--accent)',
                      borderRadius: 20, fontWeight: 500,
                    }}>
                      {shop.neighborhood}
                    </span>
                  ) : <span style={{ color: 'var(--text-hint)' }}>—</span>}
                </td>
                <td style={{ padding: '9px 8px', whiteSpace: 'nowrap', fontSize: 12 }}>
                  {shop.phone
                    ? <a href={`tel:${shop.phone}`} onClick={e => e.stopPropagation()} style={{ color: 'var(--success)' }}>{shop.phone}</a>
                    : <span style={{ color: 'var(--text-hint)' }}>—</span>
                  }
                </td>
                <td style={{ padding: '9px 8px' }}>
                  <Stars rating={shop.rating} />
                </td>
                <td style={{ padding: '9px 8px', fontSize: 12, color: 'var(--text-muted)' }}>
                  {shop.reviews_count > 0 ? shop.reviews_count : '—'}
                </td>
                <td style={{ padding: '9px 14px' }}>
                  <span style={{
                    fontSize: 10, padding: '2px 7px',
                    background: SOURCE_COLORS[shop.source] + '18',
                    color: SOURCE_COLORS[shop.source] || 'var(--text-muted)',
                    borderRadius: 20,
                    border: `0.5px solid ${SOURCE_COLORS[shop.source] || 'var(--border)'}40`,
                    whiteSpace: 'nowrap',
                  }}>
                    {shop.source}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      <div style={{
        padding: '10px 14px',
        borderTop: '0.5px solid var(--border)',
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        fontSize: 12, color: 'var(--text-muted)',
      }}>
        <span>
          {((page - 1) * limit + 1).toLocaleString('fr-FR')} –{' '}
          {Math.min(page * limit, total).toLocaleString('fr-FR')} sur{' '}
          {total.toLocaleString('fr-FR')} résultats
        </span>
        <div style={{ display: 'flex', gap: 6 }}>
          <button
            disabled={page <= 1}
            onClick={() => onPageChange(page - 1)}
            style={{ padding: '4px 10px', opacity: page <= 1 ? 0.4 : 1 }}
          >
            ← Préc.
          </button>
          <span style={{ padding: '4px 8px', fontSize: 12 }}>
            {page} / {pages}
          </span>
          <button
            disabled={page >= pages}
            onClick={() => onPageChange(page + 1)}
            style={{ padding: '4px 10px', opacity: page >= pages ? 0.4 : 1 }}
          >
            Suiv. →
          </button>
        </div>
      </div>
    </div>
  )
}
