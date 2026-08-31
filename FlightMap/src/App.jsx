import { useEffect, useMemo, useRef, useState } from 'react'
import * as d3geo from 'd3-geo'
import * as topojson from 'topojson-client'
import worldData from 'world-atlas/countries-110m.json'
import './App.css'

const WIDTH = 960
const HEIGHT = 560

const CITIES = [
  { name: 'Seoul', code: 'ICN', coords: [126.4407, 37.4602] },
  { name: 'Dubai', code: 'DXB', coords: [55.3644, 25.2532] },
  { name: 'Paris', code: 'CDG', coords: [2.5479, 49.0097] },
]

function buildArcPath(projection, from, to, samples = 100) {
  const interpolate = d3geo.geoInterpolate(from, to)
  let d = ''
  for (let i = 0; i <= samples; i++) {
    const point = projection(interpolate(i / samples))
    if (!point) continue
    d += i === 0 ? `M ${point[0]} ${point[1]}` : ` L ${point[0]} ${point[1]}`
  }
  return d
}

function App() {
  const [progress, setProgress] = useState(0)
  const rafRef = useRef(null)
  const startRef = useRef(null)
  const DURATION = 10000 // ms for the full Seoul -> Paris trip, then loop

  useEffect(() => {
    const tick = (timestamp) => {
      if (startRef.current === null) startRef.current = timestamp
      const elapsed = (timestamp - startRef.current) % DURATION
      setProgress(elapsed / DURATION)
      rafRef.current = requestAnimationFrame(tick)
    }
    rafRef.current = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(rafRef.current)
  }, [])

  const projection = useMemo(
    () =>
      d3geo
        .geoNaturalEarth1()
        .rotate([-40, 0])
        .fitSize([WIDTH, HEIGHT], { type: 'Sphere' }),
    []
  )

  const pathGenerator = useMemo(() => d3geo.geoPath(projection), [projection])

  const countries = useMemo(() => {
    const geo = topojson.feature(worldData, worldData.objects.countries)
    return geo.features
  }, [])

  const seoul = CITIES[0].coords
  const dubai = CITIES[1].coords
  const paris = CITIES[2].coords

  const legs = useMemo(
    () => [
      { from: seoul, to: dubai, path: buildArcPath(projection, seoul, dubai) },
      { from: dubai, to: paris, path: buildArcPath(projection, dubai, paris) },
    ],
    [projection]
  )

  // Plane position: first half of progress covers leg 1, second half covers leg 2
  const legIndex = progress < 0.5 ? 0 : 1
  const legT = progress < 0.5 ? progress / 0.5 : (progress - 0.5) / 0.5
  const leg = legs[legIndex]
  const interpolate = useMemo(
    () => d3geo.geoInterpolate(leg.from, leg.to),
    [leg]
  )
  const planeLngLat = interpolate(legT)
  const planePoint = projection(planeLngLat)

  const aheadLngLat = interpolate(Math.min(legT + 0.01, 1))
  const aheadPoint = projection(aheadLngLat)
  let bearing = 0
  if (planePoint && aheadPoint) {
    bearing =
      (Math.atan2(aheadPoint[1] - planePoint[1], aheadPoint[0] - planePoint[0]) *
        180) /
      Math.PI
  }

  return (
    <div className="app">
      <header className="header">
        <h1>Seoul → Dubai → Paris</h1>
        <p>실시간 애니메이션으로 보는 비행 경로</p>
      </header>

      <div className="map-wrap">
        <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} className="map-svg">
          <defs>
            <radialGradient id="ocean" cx="50%" cy="35%" r="75%">
              <stop offset="0%" stopColor="#0f2a4a" />
              <stop offset="100%" stopColor="#081a30" />
            </radialGradient>
            <filter id="glow">
              <feGaussianBlur stdDeviation="2.2" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          <rect x="0" y="0" width={WIDTH} height={HEIGHT} fill="url(#ocean)" />

          <g className="countries">
            {countries.map((feature, i) => (
              <path key={i} d={pathGenerator(feature)} className="country" />
            ))}
          </g>

          <g className="legs">
            {legs.map((l, i) => (
              <path
                key={i}
                d={l.path}
                className={`leg-line ${progress > (i === 0 ? 0 : 0.5) ? 'leg-active' : ''}`}
              />
            ))}
          </g>

          <g className="cities">
            {CITIES.map((city) => {
              const [x, y] = projection(city.coords)
              return (
                <g key={city.code} transform={`translate(${x}, ${y})`}>
                  <circle r="5" className="city-dot" />
                  <circle r="9" className="city-ring" />
                  <text x="10" y="-8" className="city-label">
                    {city.name}
                  </text>
                  <text x="10" y="6" className="city-code">
                    {city.code}
                  </text>
                </g>
              )
            })}
          </g>

          {planePoint && (
            <g
              transform={`translate(${planePoint[0]}, ${planePoint[1]}) rotate(${bearing})`}
              className="plane"
            >
              <path d="M0,-6 L12,0 L0,6 L3,0 Z" />
            </g>
          )}
        </svg>
      </div>

      <footer className="legend">
        <span className="dot" /> 도시 &nbsp;&nbsp;
        <span className="line-sample" /> 비행 경로 &nbsp;&nbsp;
        ✈ 현재 위치
      </footer>
    </div>
  )
}

export default App
