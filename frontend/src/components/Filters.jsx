import React from 'react'

export default function Filters({ filters, onChange, quartiers, sources }) {
  const set = (key, val) => onChange({ ...filters, [key]: val, page: 1 })

  return (
    <div style={{
      display: 'flex',
      flexWrap: 'wrap',
      gap: 8,
      marginBottom: 14,
      alignItems: 'center',
    }}>
      {/* Recherche texte */}
      <input
        style={{ flex: '1 1 200px', minWidth: 160 }}
        placeholder="Rechercher un salon, une adresse…"
        value={filters.q || ''}
        onChange={e => set('q', e.target.value)}
      />

      {/* Quartier */}
      <select
        style={{ minWidth: 150 }}
        value={filters.neighborhood || ''}
        onChange={e => set('neighborhood', e.target.value)}
      >
        <option value="">Tous les quartiers</option>
        {quartiers.map(q => (
          <option key={q.neighborhood} value={q.neighborhood}>
            {q.neighborhood} ({q.count})
          </option>
        ))}
      </select>

      {/* Source */}
      <select
        style={{ minWidth: 140 }}
        value={filters.source || ''}
        onChange={e => set('source', e.target.value)}
      >
        <option value="">Toutes les sources</option>
        {sources.map(s => (
          <option key={s.source} value={s.source}>{s.source}</option>
        ))}
      </select>

      {/* Note minimale */}
      <select
        style={{ minWidth: 120 }}
        value={filters.min_rating || ''}
        onChange={e => set('min_rating', e.target.value || undefined)}
      >
        <option value="">Toutes les notes</option>
        <option value="3">≥ 3 ★</option>
        <option value="4">≥ 4 ★</option>
        <option value="4.5">≥ 4.5 ★</option>
      </select>

      {/* Checkboxes */}
      {[
        { key: 'has_phone', label: 'Avec tél.' },
        { key: 'has_gps',   label: 'Avec GPS'  },
        { key: 'has_email', label: 'Avec email' },
      ].map(({ key, label }) => (
        <label key={key} style={{
          display: 'flex', alignItems: 'center', gap: 5,
          fontSize: 12, color: 'var(--text-muted)', cursor: 'pointer',
          padding: '6px 10px',
          border: '0.5px solid var(--border)',
          borderRadius: 'var(--radius)',
          background: filters[key] ? 'var(--accent-light)' : 'transparent',
          borderColor: filters[key] ? 'var(--accent)' : 'var(--border)',
        }}>
          <input
            type="checkbox"
            checked={!!filters[key]}
            onChange={e => set(key, e.target.checked ? true : undefined)}
          />
          {label}
        </label>
      ))}

      {/* Tri */}
      <select
        style={{ minWidth: 120 }}
        value={filters.sort_by || 'rating'}
        onChange={e => set('sort_by', e.target.value)}
      >
        <option value="rating">Tri : note</option>
        <option value="reviews">Tri : avis</option>
        <option value="name">Tri : nom A-Z</option>
      </select>
    </div>
  )
}
