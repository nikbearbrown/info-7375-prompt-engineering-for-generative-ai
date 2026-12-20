"use client";
import { useEffect, useRef, useState } from "react";
import "mapbox-gl/dist/mapbox-gl.css";
import type { Block, Hotel } from "../types";
import { BedDouble } from "lucide-react";
import { renderToStaticMarkup } from "react-dom/server";

type Pt = Block & { lat: number; lon: number };

// Public (pk.) token, read at build time from frontend/.env.local. Without one, the coordinate sketch is shown.
const TOKEN = process.env.NEXT_PUBLIC_MAPBOX_TOKEN ?? "";
const KIND_COLOR: Record<string, string> = { eat: "#e07a2e", event: "#c2378e", do: "#1f8f6a", drink: "#7a4dd8" };

export default function DayMap({ blocks, hotel }: { blocks: Block[]; hotel?: Hotel | null }) {
  const pts = blocks.filter((b) => b.lat != null && b.lon != null) as Pt[];
  if (pts.length < 2) return null;
  const hasEvent = pts.some((p) => p.kind === "event");
  const caption = `Stops in plan order, from listing coordinates${hasEvent ? "; event location approximate (venue area)" : ""}${hotel ? `; the bed pin is your hotel (${hotel.name})` : ""}. The dashed line shows the order, not a route.`;
  return TOKEN.startsWith("pk.")
    ? <MapboxMap pts={pts} blocks={blocks} caption={caption} hotel={hotel} />
    : <Sketch pts={pts} blocks={blocks} hotel={hotel} />;
}

function MapboxMap({ pts, blocks, caption, hotel }: { pts: Pt[]; blocks: Block[]; caption: string; hotel?: Hotel | null }) {
  const box = useRef<HTMLDivElement>(null);
  const [failed, setFailed] = useState<string | null>(null);
  const key = pts.map((p) => `${p.id}:${p.lat},${p.lon}`).join("|") + (hotel ? `|h:${hotel.lat},${hotel.lon}` : "");

  useEffect(() => {
    const el = box.current;
    if (!el) return;
    let map: import("mapbox-gl").Map | null = null;
    let cancelled = false;

    // Only start a map when it scrolls near view: browsers cap the number of WebGL contexts per page.
    const io = new IntersectionObserver(async (entries) => {
      if (!entries.some((e) => e.isIntersecting) || map || cancelled) return;
      io.disconnect();
      const mapboxgl = (await import("mapbox-gl")).default;
      if (cancelled) return;
      mapboxgl.accessToken = TOKEN;
      const coords = pts.map((p) => [p.lon, p.lat] as [number, number]);
      const all = hotel ? [...coords, [hotel.lon, hotel.lat] as [number, number]] : coords;
      const bounds = all.reduce((b, c) => b.extend(c), new mapboxgl.LngLatBounds(coords[0], coords[0]));
      map = new mapboxgl.Map({
        container: el, style: "mapbox://styles/mapbox/light-v11", bounds,
        fitBoundsOptions: { padding: 42, maxZoom: 15 }, cooperativeGestures: true,
      });
      map.addControl(new mapboxgl.NavigationControl({ showCompass: false }), "top-right");
      map.on("error", (e) => {
        const status = (e.error as { status?: number } | undefined)?.status;
        if (status === 401 || status === 403 || /access token/i.test(String(e.error?.message)))
          setFailed("Mapbox refused the token (invalid, or not allowed for this site's URL), so this is the coordinate sketch.");
      });
      map.on("load", () => {
        if (!map) return;
        map.addSource("order", { type: "geojson", data: { type: "Feature", properties: {}, geometry: { type: "LineString", coordinates: coords } } });
        map.addLayer({ id: "order", type: "line", source: "order", paint: { "line-color": "#2a62ea", "line-width": 2, "line-dasharray": [2, 2], "line-opacity": 0.7 } });
      });
      pts.forEach((p) => {
        const dot = document.createElement("div");
        dot.className = "map-pin";
        dot.style.background = KIND_COLOR[p.kind ?? ""] ?? "#14161a";
        dot.textContent = String(blocks.indexOf(p) + 1);
        dot.setAttribute("aria-label", `${p.start} ${p.place}`);
        const pop = new mapboxgl.Popup({ offset: 16, closeButton: false }).setText(`${p.start}–${p.end} · ${p.place}`);
        new mapboxgl.Marker({ element: dot }).setLngLat([p.lon, p.lat]).setPopup(pop).addTo(map!);
      });
      if (hotel) {
        const bed = document.createElement("div");
        bed.className = "map-pin map-hotel";
        bed.innerHTML = renderToStaticMarkup(<BedDouble size={15} strokeWidth={2} />);
        bed.setAttribute("aria-label", `Your hotel: ${hotel.name}`);
        const pop = new mapboxgl.Popup({ offset: 16, closeButton: false }).setText(`Your hotel · ${hotel.name}`);
        new mapboxgl.Marker({ element: bed }).setLngLat([hotel.lon, hotel.lat]).setPopup(pop).addTo(map!);
      }
    }, { rootMargin: "300px" });
    io.observe(el);
    return () => { cancelled = true; io.disconnect(); map?.remove(); };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- `key` captures every coordinate the map draws
  }, [key]);

  if (failed) return <figure className="daymap"><Sketch pts={pts} blocks={blocks} hotel={hotel} bare /><figcaption>{failed}</figcaption></figure>;
  return (
    <figure className="daymap mapbox">
      <div ref={box} className="mapbox-box" />
      <figcaption>{caption}</figcaption>
    </figure>
  );
}

// A plain coordinate sketch of one day's stops (no map tiles, no key): order and spread, not streets.
function Sketch({ pts, blocks, bare, hotel }: { pts: Pt[]; blocks: Block[]; bare?: boolean; hotel?: Hotel | null }) {
  const lats = [...pts.map((p) => p.lat), ...(hotel ? [hotel.lat] : [])];
  const lons = [...pts.map((p) => p.lon), ...(hotel ? [hotel.lon] : [])];
  const [la0, la1, lo0, lo1] = [Math.min(...lats), Math.max(...lats), Math.min(...lons), Math.max(...lons)];
  const W = 200, H = 150, pad = 18;
  const sx = (lon: number) => pad + ((lon - lo0) / (lo1 - lo0 || 1e-6)) * (W - 2 * pad);
  const sy = (lat: number) => H - pad - ((lat - la0) / (la1 - la0 || 1e-6)) * (H - 2 * pad);
  const km = Math.round(Math.hypot((la1 - la0) * 111, (lo1 - lo0) * 111 * Math.cos((la0 * Math.PI) / 180)) * 10) / 10;
  const svg = (
    <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Sketch of ${pts.length} stops`}>
      <polyline points={pts.map((p) => `${sx(p.lon)},${sy(p.lat)}`).join(" ")} />
      {pts.map((p) => (
        <g key={p.id}>
          <circle cx={sx(p.lon)} cy={sy(p.lat)} r={9} />
          <text x={sx(p.lon)} y={sy(p.lat) + 3.5} textAnchor="middle">{blocks.indexOf(p) + 1}</text>
        </g>
      ))}
      {hotel && (
        <g className="sketch-hotel" aria-label={`Your hotel: ${hotel.name}`}>
          <rect x={sx(hotel.lon) - 9} y={sy(hotel.lat) - 9} width={18} height={18} rx={4} />
          <BedDouble x={sx(hotel.lon) - 6} y={sy(hotel.lat) - 6} width={12} height={12} strokeWidth={2} />
        </g>
      )}
    </svg>
  );
  if (bare) return svg;
  return (
    <figure className="daymap">
      {svg}
      <figcaption>Stop order from listing coordinates{hotel ? " · bed pin = your hotel" : ""} · spread ≈ {km} km · a sketch, not a street map</figcaption>
    </figure>
  );
}
