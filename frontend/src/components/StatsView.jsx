import React from 'react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  PieChart, Pie, Cell, ResponsiveContainer, Legend,
} from 'recharts'

const PIE_COLORS = ['#1d4a2e', '#185fa5', '#854f0b', '#5f3e8a', '#0f6e56', '#a32d2d']

export default function StatsView({ stats }) {
  if (!stats) return (
    <div style={{ textAlign: 'center', padding: 40, color: 'var(--text-muted)' }}>
      Chargement des statistiques…
    </div>
  )

  const completeness = [
    { name: 'Téléphone', value: stats.with_phone, fill: '#185fa5' },
    { name: 'GPS',       value: stats.with_gps,   fill: '#0f6e56' },
    { name: 'Email',     value: stats.with_email,  fill: '#854f0b' },
    { name: 'Horaires',  value: stats.with_hours,  fill: '#5f3e8a' },
    { name: 'Note',      value: stats.with_rating, fill: '#ba7517' },
  ]

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>

      {/* Top quartiers */}
      <div style={cardStyle}>
        <h3 style={titleStyle}>Top quartiers par nombre de salons</h3>
        <ResponsiveContainer width="100%" height={280}>
          <BarChart
            data={stats.top_neighborhoods?.slice(0, 12) || []}
            margin={{ top: 4, right: 16, left: 0, bottom: 60 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
            <XAxis
              dataKey="neighborhood"
              tick={{ fontSize: 11, fill: 'var(--text-muted)' }}
              angle={-35}
              textAnchor="end"
              interval={0}
            />
            <YAxis tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
            <Tooltip
              contentStyle={{ fontSize: 12, borderRadius: 8, border: '0.5px solid var(--border)' }}
              formatter={(v) => [v, 'Salons']}
            />
            <Bar dataKey="count" fill="#1d4a2e" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>

        {/* Sources */}
        <div style={cardStyle}>
          <h3 style={titleStyle}>Répartition par source</h3>
          <ResponsiveContainer width="100%" height={240}>
            <PieChart>
              <Pie
                data={stats.sources || []}
                dataKey="count"
                nameKey="source"
                cx="50%" cy="50%"
                outerRadius={80}
                label={({ source, percent }) =>
                  `${source?.split('.')[0]} ${(percent * 100).toFixed(0)}%`
                }
                labelLine={false}
              >
                {(stats.sources || []).map((_, i) => (
                  <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{ fontSize: 12, borderRadius: 8, border: '0.5px solid var(--border)' }}
                formatter={(v, n) => [v + ' salons', n]}
              />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Complétude */}
        <div style={cardStyle}>
          <h3 style={titleStyle}>Complétude des données</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 12, marginTop: 12 }}>
            {completeness.map(({ name, value, fill }) => {
              const pct = stats.total > 0 ? Math.round((value / stats.total) * 100) : 0
              return (
                <div key={name}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, marginBottom: 4 }}>
                    <span style={{ color: 'var(--text-muted)' }}>{name}</span>
                    <span style={{ fontWeight: 500 }}>{value.toLocaleString('fr-FR')} <span style={{ color: 'var(--text-hint)' }}>({pct}%)</span></span>
                  </div>
                  <div style={{ height: 6, background: 'var(--surface2)', borderRadius: 3, overflow: 'hidden' }}>
                    <div style={{ height: '100%', width: `${pct}%`, background: fill, borderRadius: 3, transition: 'width 0.6s' }} />
                  </div>
                </div>
              )
            })}
          </div>
        </div>

      </div>
    </div>
  )
}

const cardStyle = {
  background: 'var(--surface)',
  border: '0.5px solid var(--border)',
  borderRadius: 'var(--radius-lg)',
  padding: '16px 20px',
}

const titleStyle = {
  fontSize: 14,
  fontWeight: 500,
  marginBottom: 12,
  color: 'var(--text)',
}
