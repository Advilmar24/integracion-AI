import { useEffect, useRef } from 'react'
import styles from './JarvisCore.module.css'

/*
 * JarvisCore: reactor/átomo naranja en 3D dibujado en canvas 2D con
 * proyección propia (sin three.js). Capas, todas en composición aditiva:
 *   malla geodésica · núcleo con bloom · rayos radiales · cintas orbitales
 *   · nube de partículas · ondas de choque (speaking).
 * Toda la geometría vive en "unidades R" (R = radio de la esfera).
 */

const TAU = Math.PI * 2
const CAM = 7 // distancia de cámara (en R) para la perspectiva
const R_FRAC = 0.33 // radio de la esfera respecto al lado de la caja
const CANVAS_SCALE = 1.7 // el canvas mide 1.7× la caja (inset -35%)

// Parámetros por estado; se interpolan suavemente cada frame.
const PRESETS = {
  idle: { scale: 1, rot: 1, ring: 1, mesh: 0.8, core: 0.8, coreFreq: 0.25, coreAmp: 0.08, ray: 1, rayFlick: 0.15, rayFreq: 1.3, attract: 0, emit: 0, voice: 0 },
  listening: { scale: 0.92, rot: 1.2, ring: 1.4, mesh: 0.9, core: 1.15, coreFreq: 0.6, coreAmp: 0.1, ray: 0.62, rayFlick: 0.45, rayFreq: 9, attract: 1, emit: 0, voice: 0 },
  thinking: { scale: 1, rot: 3.6, ring: 3.8, mesh: 1.45, core: 1, coreFreq: 1, coreAmp: 0.18, ray: 1, rayFlick: 0.25, rayFreq: 3, attract: 0.3, emit: 0, voice: 0 },
  speaking: { scale: 1.08, rot: 1.5, ring: 1.8, mesh: 0.95, core: 1.25, coreFreq: 0.5, coreAmp: 0.1, ray: 1.25, rayFlick: 0.1, rayFreq: 2, attract: 0, emit: 1, voice: 1 },
}
const KEYS = Object.keys(PRESETS.idle)

const PCOLORS = ['#ff9a3c', '#ffb35c', '#ff6a3d']

const rand = (a, b) => a + Math.random() * (b - a)

/* ---------- matrices 3×3 (arrays planos de 9) ---------- */
const mul = (a, b) => [
  a[0] * b[0] + a[1] * b[3] + a[2] * b[6], a[0] * b[1] + a[1] * b[4] + a[2] * b[7], a[0] * b[2] + a[1] * b[5] + a[2] * b[8],
  a[3] * b[0] + a[4] * b[3] + a[5] * b[6], a[3] * b[1] + a[4] * b[4] + a[5] * b[7], a[3] * b[2] + a[4] * b[5] + a[5] * b[8],
  a[6] * b[0] + a[7] * b[3] + a[8] * b[6], a[6] * b[1] + a[7] * b[4] + a[8] * b[7], a[6] * b[2] + a[7] * b[5] + a[8] * b[8],
]
const rotX = (t) => { const c = Math.cos(t), s = Math.sin(t); return [1, 0, 0, 0, c, -s, 0, s, c] }
const rotY = (t) => { const c = Math.cos(t), s = Math.sin(t); return [c, 0, s, 0, 1, 0, -s, 0, c] }
const rotZ = (t) => { const c = Math.cos(t), s = Math.sin(t); return [c, -s, 0, s, c, 0, 0, 0, 1] }

/* ---------- geometría precalculada ---------- */
function buildGeodesic(level) {
  const p = (1 + Math.sqrt(5)) / 2
  let verts = [
    [-1, p, 0], [1, p, 0], [-1, -p, 0], [1, -p, 0], [0, -1, p], [0, 1, p],
    [0, -1, -p], [0, 1, -p], [p, 0, -1], [p, 0, 1], [-p, 0, -1], [-p, 0, 1],
  ].map(([x, y, z]) => { const l = Math.hypot(x, y, z); return [x / l, y / l, z / l] })
  let faces = [
    [0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
    [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1],
  ]
  for (let l = 0; l < level; l++) {
    const cache = new Map()
    const mid = (a, b) => {
      const key = a < b ? `${a}_${b}` : `${b}_${a}`
      if (cache.has(key)) return cache.get(key)
      const [x1, y1, z1] = verts[a], [x2, y2, z2] = verts[b]
      const x = x1 + x2, y = y1 + y2, z = z1 + z2, len = Math.hypot(x, y, z)
      verts.push([x / len, y / len, z / len])
      cache.set(key, verts.length - 1)
      return verts.length - 1
    }
    const next = []
    for (const [a, b, c] of faces) {
      const ab = mid(a, b), bc = mid(b, c), ca = mid(c, a)
      next.push([a, ab, ca], [b, bc, ab], [c, ca, bc], [ab, bc, ca])
    }
    faces = next
  }
  const edgeSet = new Set()
  const edges = []
  for (const [a, b, c] of faces) {
    for (const [i, j] of [[a, b], [b, c], [c, a]]) {
      const key = i < j ? i * 10000 + j : j * 10000 + i
      if (!edgeSet.has(key)) { edgeSet.add(key); edges.push(i, j) }
    }
  }
  const v = new Float32Array(verts.length * 3)
  verts.forEach((q, i) => { v[i * 3] = q[0]; v[i * 3 + 1] = q[1]; v[i * 3 + 2] = q[2] })
  return { verts: v, count: verts.length, edges: Uint16Array.from(edges) }
}

function buildRays(n) {
  const rays = []
  for (let i = 0; i < n; i++) {
    // dirección uniforme en la esfera
    const z = rand(-1, 1), a = rand(0, TAU), s = Math.sqrt(1 - z * z)
    const long = Math.random() < 0.3
    rays.push({
      x: s * Math.cos(a), y: s * Math.sin(a), z,
      len: long ? rand(1.35, 1.9) : rand(0.6, 1.3),
      ph: rand(0, TAU), ph2: rand(0, TAU), w: rand(0.7, 1.3),
    })
  }
  return rays
}

const RINGS = [
  { r: 1.0, w: 0.034, incl: 1.15, az: 0.2, prec: 0.22, spin: 1.1, pat: 2 },
  { r: 1.12, w: 0.028, incl: -0.75, az: 2.1, prec: -0.17, spin: -0.85, pat: 3 },
  { r: 0.92, w: 0.04, incl: 0.25, az: 4.0, prec: 0.12, spin: 1.45, pat: 2 },
]

// Grupos de órbita de partículas: 0 = capa esférica, 1..4 = anillos, 5 = chispas
function buildParticles(total) {
  const groups = [rotX(0)]
  for (let g = 0; g < 4; g++) groups.push(mul(rotZ(rand(-1.3, 1.3)), rotX(rand(-1.2, 1.2))))
  groups.push(mul(rotZ(0.4), rotX(0.3)))
  const per = [[], [], []]
  for (let i = 0; i < total; i++) {
    const u = Math.random()
    let g, r, h, rxy
    if (u < 0.42) {
      g = 0
      r = rand(1.0, 1.32)
      const c = rand(-1, 1)
      h = r * c
      rxy = r * Math.sqrt(1 - c * c)
    } else if (u < 0.95) {
      g = 1 + Math.floor(Math.random() * 4)
      r = rand(1.05, 1.35) + (Math.random() - 0.5) * 0.04
      h = (Math.random() - 0.5) * 0.06
      rxy = r
    } else {
      g = 5
      r = rand(1.4, 2.1)
      const c = rand(-1, 1)
      h = r * c
      rxy = r * Math.sqrt(1 - c * c)
    }
    // los anillos giran todos en el mismo sentido (alternando por grupo); la capa y las chispas, al azar
    const dir = g >= 1 && g <= 4 ? (g % 2 ? 1 : -1) : Math.random() < 0.5 ? -1 : 1
    const speed = (g === 0 ? rand(0.12, 0.35) : g === 5 ? rand(0.05, 0.15) : rand(0.25, 0.7)) * dir
    per[Math.floor(Math.random() * 3)].push({
      g, h, rxy, a: rand(0, TAU), w: speed,
      em: Math.random() < 0.4 ? rand(0, 1) : -1,
      sz: g === 5 ? rand(1.4, 2.2) : rand(0.6, 1.25),
      al: rand(0.45, 1),
    })
  }
  // Empaquetado por color en Float32Array
  return {
    groups,
    buckets: per.map((list) => {
      const n = list.length
      const d = new Float32Array(n * 8)
      list.forEach((q, i) => {
        const o = i * 8
        d[o] = q.g; d[o + 1] = q.h; d[o + 2] = q.rxy; d[o + 3] = q.a
        d[o + 4] = q.w; d[o + 5] = q.em; d[o + 6] = q.sz; d[o + 7] = q.al
      })
      return { n, d }
    }),
  }
}

function makeSprite(stops, px = 128) {
  const c = document.createElement('canvas')
  c.width = c.height = px
  const x = c.getContext('2d')
  const h = px / 2
  const g = x.createRadialGradient(h, h, 0, h, h, h)
  for (const [o, col] of stops) g.addColorStop(o, col)
  x.fillStyle = g
  x.fillRect(0, 0, px, px)
  return c
}

// ruido "tipo voz": suma de senos de varias frecuencias, normalizado a 0..1
const voiceNoise = (t) => {
  const v = Math.sin(t * 7.3) * 0.45 + Math.sin(t * 13.7 + 1.3) * 0.3 + Math.sin(t * 23.1 + 2.1) * 0.15 + Math.sin(t * 3.1 + 0.5) * 0.25
  const n = 0.5 + v * 0.55
  return n < 0 ? 0 : n > 1 ? 1 : n
}

export default function JarvisCore({ state, size = 300 }) {
  const canvasRef = useRef(null)
  const stateRef = useRef(state)

  useEffect(() => {
    stateRef.current = state
  }, [state])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return undefined
    const ctx = canvas.getContext('2d')
    if (!ctx) return undefined

    const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false

    const geo = buildGeodesic(2)
    const rays = buildRays(26)
    const parts = buildParticles(2000)
    const sprites = {
      bloom: makeSprite([[0, 'rgba(255,170,60,0.55)'], [0.3, 'rgba(255,120,20,0.22)'], [0.65, 'rgba(255,90,10,0.06)'], [1, 'rgba(255,80,0,0)']], 256),
      mid: makeSprite([[0, 'rgba(255,230,150,0.95)'], [0.35, 'rgba(255,170,50,0.5)'], [1, 'rgba(255,120,0,0)']]),
      hot: makeSprite([[0, 'rgba(255,255,245,1)'], [0.25, 'rgba(255,246,201,0.95)'], [0.55, 'rgba(255,211,77,0.55)'], [1, 'rgba(255,138,0,0)']]),
      spark: makeSprite([[0, 'rgba(255,240,210,1)'], [0.3, 'rgba(255,160,70,0.5)'], [1, 'rgba(255,110,40,0)']], 32),
    }

    const P = { ...(PRESETS[stateRef.current] || PRESETS.idle) }
    const proj = new Float32Array(geo.count * 3)
    const bins = [[], [], [], []]
    const waves = []
    let W = 0, H = 0, dpr = 1, boxPx = 0
    let raf = 0, last = 0, time = 0
    let ax = 0.35, ay = 0, ringPh = 0, partT = 0, lastWave = 0

    const resize = () => {
      const rect = canvas.getBoundingClientRect()
      dpr = Math.min(2, window.devicePixelRatio || 1)
      W = Math.max(1, Math.round(rect.width * dpr))
      H = Math.max(1, Math.round(rect.height * dpr))
      boxPx = rect.width / CANVAS_SCALE
      if (canvas.width !== W || canvas.height !== H) {
        canvas.width = W
        canvas.height = H
      }
    }

    const draw = (dt) => {
      // interpolación suave hacia el preset del estado actual
      const target = PRESETS[stateRef.current] || PRESETS.idle
      const k = 1 - Math.exp(-dt * 3)
      for (const key of KEYS) P[key] += (target[key] - P[key]) * k

      time += dt
      ay += dt * 0.32 * P.rot
      ax += dt * 0.13 * P.rot
      ringPh += dt * P.ring
      partT += dt * (0.6 + P.rot * 0.4)

      const t = time
      const voice = voiceNoise(t)
      const cx = W / 2, cy = H / 2
      const pulse = 1 + P.coreAmp * Math.sin(TAU * P.coreFreq * t) + P.voice * (voice - 0.5) * 0.35
      const breathe = 1 + 0.012 * Math.sin(t * 1.7) + P.voice * (voice - 0.5) * 0.03
      const R = boxPx * R_FRAC * dpr * P.scale * breathe
      const M = mul(rotX(ax), rotY(ay))
      const px = Math.max(1, dpr)

      ctx.setTransform(1, 0, 0, 1, 0, 0)
      ctx.globalCompositeOperation = 'source-over'
      ctx.clearRect(0, 0, W, H)
      ctx.globalCompositeOperation = 'lighter'
      ctx.lineCap = 'round'

      const persp = (z) => CAM / (CAM - z)

      /* ---- bloom de fondo ---- */
      const bloomS = R * 4.2 * (0.9 + 0.1 * pulse)
      ctx.globalAlpha = Math.min(1, 0.55 * P.core)
      ctx.drawImage(sprites.bloom, cx - bloomS / 2, cy - bloomS / 2, bloomS, bloomS)

      /* ---- malla geodésica ---- */
      const v = geo.verts
      for (let i = 0; i < geo.count; i++) {
        const o = i * 3
        const x = v[o], y = v[o + 1], z = v[o + 2]
        const X = M[0] * x + M[1] * y + M[2] * z
        const Y = M[3] * x + M[4] * y + M[5] * z
        const Z = M[6] * x + M[7] * y + M[8] * z
        const f = persp(Z) * R
        proj[o] = cx + X * f
        proj[o + 1] = cy + Y * f
        proj[o + 2] = Z
      }
      for (const b of bins) b.length = 0
      const e = geo.edges
      for (let i = 0; i < e.length; i += 2) {
        const z = (proj[e[i] * 3 + 2] + proj[e[i + 1] * 3 + 2]) * 0.5
        let bi = Math.floor((z + 1) * 2)
        if (bi < 0) bi = 0
        else if (bi > 3) bi = 3
        bins[bi].push(e[i], e[i + 1])
      }
      ctx.strokeStyle = '#ff7a1a'
      ctx.lineWidth = Math.max(0.6, R * 0.007)
      for (let b = 0; b < 4; b++) {
        const list = bins[b]
        if (!list.length) continue
        ctx.globalAlpha = Math.min(1, (0.25 + 0.25 * (b / 3)) * P.mesh)
        ctx.beginPath()
        for (let i = 0; i < list.length; i += 2) {
          const a = list[i] * 3, c = list[i + 1] * 3
          ctx.moveTo(proj[a], proj[a + 1])
          ctx.lineTo(proj[c], proj[c + 1])
        }
        ctx.stroke()
      }
      // vértices frontales como puntos de luz
      ctx.fillStyle = '#ffb35c'
      const vs = 1.6 * px
      for (let i = 0; i < geo.count; i++) {
        const o = i * 3
        const z = proj[o + 2]
        if (z < 0.1) continue
        ctx.globalAlpha = Math.min(1, z * 0.7 * P.mesh)
        ctx.fillRect(proj[o] - vs / 2, proj[o + 1] - vs / 2, vs, vs)
      }

      /* ---- rayos radiales ---- */
      for (let i = 0; i < rays.length; i++) {
        const r = rays[i]
        const X = M[0] * r.x + M[1] * r.y + M[2] * r.z
        const Y = M[3] * r.x + M[4] * r.y + M[5] * r.z
        const Z = M[6] * r.x + M[7] * r.y + M[8] * r.z
        const flick = 1 - P.rayFlick * (0.5 + 0.5 * Math.sin(t * P.rayFreq * r.w + r.ph))
        const vr = voiceNoise(t * (0.8 + r.w * 0.4) + r.ph2 * 3)
        const vLen = 1 + P.voice * (vr - 0.5) * 0.9
        const len = r.len * P.ray * vLen * (0.94 + 0.06 * flick)
        const f = persp(Z * len) * R * len
        const ex = cx + X * f, ey = cy + Y * f
        const bright = flick * (1 - P.voice * 0.5 + P.voice * vr) * (0.75 + 0.25 * (Z + 1) * 0.5)
        if (bright <= 0.02) continue
        const g = ctx.createLinearGradient(cx, cy, ex, ey)
        g.addColorStop(0, 'rgba(255,236,190,1)')
        g.addColorStop(0.45, 'rgba(255,140,26,0.85)')
        g.addColorStop(1, 'rgba(255,120,20,0)')
        ctx.strokeStyle = g
        ctx.globalAlpha = Math.min(1, 0.22 * bright)
        ctx.lineWidth = Math.max(2, R * 0.03)
        ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(ex, ey); ctx.stroke()
        ctx.globalAlpha = Math.min(1, 0.9 * bright)
        ctx.lineWidth = Math.max(0.8, R * 0.008)
        ctx.beginPath(); ctx.moveTo(cx, cy); ctx.lineTo(ex, ey); ctx.stroke()
      }

      /* ---- cintas orbitales ---- */
      const SEG = 96, CH = 3
      for (let ri = 0; ri < RINGS.length; ri++) {
        const ring = RINGS[ri]
        const Q = mul(M, mul(rotY(ring.az + ringPh * ring.prec), rotX(ring.incl)))
        const spin = ringPh * ring.spin
        const rr = ring.r * (1 + 0.015 * Math.sin(t * 2 + ri))
        const baseW = ring.w * R
        // pasada: [multiplicador de ancho, alfa, color]
        for (let pass = 0; pass < 3; pass++) {
          const wm = pass === 0 ? 3.2 : pass === 1 ? 1.5 : 0.45
          const am = pass === 0 ? 0.1 : pass === 1 ? 0.32 : 0.85
          ctx.strokeStyle = pass === 2 ? '#ffd9a0' : '#ff7a1a'
          for (let s = 0; s < SEG; s += CH) {
            const am0 = (s + CH / 2) / SEG * TAU
            const mx = Math.cos(am0), mz = Math.sin(am0)
            const Zm = (Q[6] * mx + Q[8] * mz) * rr
            const depth = (Zm / rr + 1) * 0.5
            const pat = 0.5 + 0.5 * Math.sin(am0 * ring.pat + spin * 2.2)
            const pat2 = 0.5 + 0.5 * Math.sin(am0 * 5 - spin * 3.1 + ri)
            const lw = baseW * wm * (0.45 + 0.55 * pat) * (0.7 + 0.3 * depth)
            ctx.globalAlpha = Math.min(1, am * (0.35 + 0.65 * pat * (0.6 + 0.4 * pat2)) * (0.45 + 0.55 * depth))
            ctx.lineWidth = Math.max(0.5, lw)
            ctx.beginPath()
            for (let j = 0; j <= CH; j++) {
              const a = (s + j) / SEG * TAU
              const x = Math.cos(a) * rr, z = Math.sin(a) * rr
              const X = Q[0] * x + Q[2] * z
              const Y = Q[3] * x + Q[5] * z
              const Z = Q[6] * x + Q[8] * z
              const f = persp(Z) * R
              if (j === 0) ctx.moveTo(cx + X * f, cy + Y * f)
              else ctx.lineTo(cx + X * f, cy + Y * f)
            }
            ctx.stroke()
          }
        }
      }

      /* ---- nube de partículas ---- */
      const GM = parts.groups.map((g) => mul(M, g))
      const frac = boxPx < 220 ? 0.45 : boxPx < 300 ? 0.75 : 1
      const attract = P.attract, emit = P.emit
      const sprS = 7 * px
      for (let c = 0; c < 3; c++) {
        const { n, d } = parts.buckets[c]
        const lim = Math.ceil(n * frac)
        ctx.fillStyle = PCOLORS[c]
        for (let i = 0; i < lim; i++) {
          const o = i * 8
          const gi = d[o]
          const G = GM[gi]
          const ang = d[o + 3] + d[o + 4] * partT
          let rxy = d[o + 2], h = d[o + 1]
          // atracción hacia la esfera (listening)
          if (attract > 0.001) {
            const rad = Math.hypot(rxy, h)
            const target = 1 + (rad - 1) * 0.25
            const m = 1 + (target / rad - 1) * attract * (gi === 5 ? 0.6 : 1)
            rxy *= m; h *= m
          }
          let alpha = d[o + 7]
          // expulsión hacia fuera (speaking)
          const em = d[o + 5]
          if (em >= 0 && emit > 0.001) {
            const ph = (partT * 0.45 + em) % 1
            const m = 1 + emit * ph * 0.9
            rxy *= m; h *= m
            alpha *= 1 - emit * ph * ph
          }
          const x = Math.cos(ang) * rxy, z = Math.sin(ang) * rxy, y = h
          const X = G[0] * x + G[1] * y + G[2] * z
          const Y = G[3] * x + G[4] * y + G[5] * z
          const Z = G[6] * x + G[7] * y + G[8] * z
          const rad = Math.hypot(rxy, h) || 1
          const depth = (Z / rad + 1) * 0.5
          const f = persp(Z) * R
          const sx = cx + X * f, sy = cy + Y * f
          const a = alpha * (0.25 + 0.75 * depth)
          if (a < 0.03) continue
          if (gi === 5) {
            ctx.globalAlpha = Math.min(1, a * 0.9)
            ctx.drawImage(sprites.spark, sx - sprS / 2, sy - sprS / 2, sprS, sprS)
          } else {
            const s = d[o + 6] * px * (0.7 + 0.8 * depth)
            ctx.globalAlpha = Math.min(1, a)
            ctx.fillRect(sx - s / 2, sy - s / 2, s, s)
          }
        }
      }

      /* ---- ondas de choque (speaking) ---- */
      if (P.voice > 0.35 && t - lastWave > 0.4) {
        lastWave = t
        waves.push({ born: t, amp: 0.6 + voice * 0.4 })
      }
      for (let i = waves.length - 1; i >= 0; i--) {
        const w = waves[i]
        const life = (t - w.born) / 1.3
        if (life >= 1) { waves.splice(i, 1); continue }
        const ease = 1 - (1 - life) * (1 - life)
        const rad = R * (0.5 + ease * 1.7)
        const fade = (1 - life) * w.amp * Math.max(P.voice, 0.2)
        ctx.strokeStyle = '#ff8c1a'
        ctx.globalAlpha = Math.min(1, 0.18 * fade)
        ctx.lineWidth = R * 0.08 * (1 - life * 0.6)
        ctx.beginPath(); ctx.arc(cx, cy, rad, 0, TAU); ctx.stroke()
        ctx.strokeStyle = '#ffd08a'
        ctx.globalAlpha = Math.min(1, 0.7 * fade)
        ctx.lineWidth = Math.max(0.8, R * 0.012)
        ctx.beginPath(); ctx.arc(cx, cy, rad, 0, TAU); ctx.stroke()
      }

      /* ---- núcleo ---- */
      const cg = P.core * pulse
      const midS = R * 1.7 * pulse
      ctx.globalAlpha = Math.min(1, 0.75 * cg)
      ctx.drawImage(sprites.mid, cx - midS / 2, cy - midS / 2, midS, midS)
      const hotS = R * 0.85 * (0.85 + 0.15 * pulse)
      ctx.globalAlpha = Math.min(1, 0.95 * cg)
      ctx.drawImage(sprites.hot, cx - hotS / 2, cy - hotS / 2, hotS, hotS)
      ctx.globalAlpha = Math.min(1, 0.8 * cg)
      ctx.drawImage(sprites.hot, cx - hotS / 4, cy - hotS / 4, hotS / 2, hotS / 2)

      ctx.globalAlpha = 1
      ctx.globalCompositeOperation = 'source-over'
    }

    const loop = (now) => {
      raf = requestAnimationFrame(loop)
      const dt = last ? Math.min(0.05, (now - last) / 1000) : 0.016
      last = now
      draw(dt)
    }
    const start = () => {
      if (raf || reduced) return
      last = 0
      raf = requestAnimationFrame(loop)
    }
    const stop = () => {
      cancelAnimationFrame(raf)
      raf = 0
    }
    const renderStatic = () => {
      // frame estático: fija el preset idle y avanza a un instante vistoso
      time = 2.2; ax = 0.55; ay = 0.9; ringPh = 1.3; partT = 3
      Object.assign(P, PRESETS.idle)
      draw(0)
    }

    const ro = new ResizeObserver(() => {
      resize()
      if (reduced) renderStatic()
    })
    ro.observe(canvas)
    resize()

    const onVis = () => {
      if (document.hidden) stop()
      else start()
    }

    if (reduced) {
      renderStatic()
    } else {
      document.addEventListener('visibilitychange', onVis)
      if (!document.hidden) start()
    }

    return () => {
      stop()
      ro.disconnect()
      document.removeEventListener('visibilitychange', onVis)
    }
  }, [])

  return (
    <div
      className={styles.root}
      data-state={state}
      style={{ '--size': `${size}px` }}
      aria-hidden="true"
    >
      <canvas ref={canvasRef} className={styles.canvas} />
    </div>
  )
}
