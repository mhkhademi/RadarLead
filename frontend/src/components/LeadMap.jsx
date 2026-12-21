import React, { useEffect, useRef } from 'react'
import L from 'leaflet'

export default function LeadMap({ leads, onSelectLead }) {
  const containerRef = useRef(null)
  const mapRef = useRef(null)
  const layerRef = useRef(null)

  const geoLeads = leads.filter(
    (l) => typeof l.lat === 'number' && typeof l.lng === 'number' && !Number.isNaN(l.lat)
  )

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return
    const map = L.map(containerRef.current, {
      center: [35.6892, 51.389],
      zoom: 12,
      scrollWheelZoom: true,
    })
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap',
      maxZoom: 19,
    }).addTo(map)
    layerRef.current = L.layerGroup().addTo(map)
    mapRef.current = map

    return () => {
      map.remove()
      mapRef.current = null
    }
  }, [])

  useEffect(() => {
    if (!mapRef.current || !layerRef.current) return
    layerRef.current.clearLayers()

    if (geoLeads.length === 0) return

    const bounds = []
    geoLeads.forEach((lead) => {
      const color = lead.score >= 70 ? '#10b981' : lead.score >= 45 ? '#f59e0b' : '#6366f1'
      const marker = L.circleMarker([lead.lat, lead.lng], {
        radius: 9,
        fillColor: color,
        color: '#ffffff',
        weight: 2,
        opacity: 1,
        fillOpacity: 0.9,
      })

      const phone = (lead.mobiles && lead.mobiles[0]) || (lead.landlines && lead.landlines[0]) || '—'
      marker.bindPopup(`
        <div style="text-align:right; min-width:170px;">
          <div style="font-weight:700; font-size:13px; margin-bottom:4px;">${lead.name}</div>
          <div style="font-size:12px; color:#475569; margin-bottom:2px;">امتیاز: <b>${lead.score}</b></div>
          <div style="font-size:12px; color:#475569; direction:ltr; text-align:right;">${phone}</div>
        </div>
      `)
      marker.on('click', () => onSelectLead(lead))
      marker.addTo(layerRef.current)
      bounds.push([lead.lat, lead.lng])
    })

    if (bounds.length > 0) {
      mapRef.current.fitBounds(bounds, { padding: [40, 40], maxZoom: 14 })
    }
  }, [geoLeads.length, leads])

  return (
    <div className="relative rounded-2xl overflow-hidden border border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900">
      <div ref={containerRef} className="w-full h-[520px] z-0" />
      {geoLeads.length === 0 && (
        <div className="absolute inset-0 flex items-center justify-center bg-slate-950/60 backdrop-blur-sm text-slate-200 text-sm">
          هیچ لیدی با مختصات جغرافیایی در فیلتر فعلی پیدا نشد.
        </div>
      )}
      <div className="absolute bottom-3 right-3 z-[400] bg-slate-900/90 text-slate-100 text-xs px-3 py-1.5 rounded-full border border-slate-700 backdrop-blur">
        {geoLeads.length.toLocaleString('fa-IR')} موقعیت روی نقشه
      </div>
    </div>
  )
}
