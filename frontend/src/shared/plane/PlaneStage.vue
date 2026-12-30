<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as THREE from 'three'
import { PATHS, pickPath, type Path } from './paths'
import { FACES, PLANE_LENGTH, VERTS } from './geometry'
import { plane, reduceMotion, type PlaneMode } from './plane'

const canvas = ref<HTMLCanvasElement | null>(null)

const LOOK = { rest: { size: 150, tilt: 0.32 }, fly: { size: 96, tilt: 0.6 } }
const REST_DIR = new THREE.Vector3(1, 0.1, -0.45).normalize()

let renderer: THREE.WebGLRenderer | null = null
let raf = 0
const scene = new THREE.Scene()
const camera = new THREE.OrthographicCamera(0, 1, 0, -1, -2000, 2000)
camera.position.set(0, 0, 1000)
const body = new THREE.Group()

const pos = new THREE.Vector2(-999, -999)
const vel = new THREE.Vector2()
const heading = REST_DIR.clone()
let roll = 0
let lastAngle = 0
let flyStart = 0
let path: Path = PATHS[0]
let clockPrev = 0
let size: number = LOOK.rest.size
let tilt: number = LOOK.rest.tilt

function cssColor(name: string, fallback: string): THREE.Color {
  const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim()
  return new THREE.Color(v || fallback)
}

const wingMat = new THREE.MeshStandardMaterial({ color: 0xf7f6f2, roughness: 0.9, side: THREE.DoubleSide, flatShading: true })
const bellyMat = new THREE.MeshStandardMaterial({ roughness: 0.9, side: THREE.DoubleSide, flatShading: true })
const creaseMat = new THREE.LineBasicMaterial({ transparent: true, opacity: 0.9 })

function paint(): void {
  const ai = cssColor('--c-ai', '#4f46e5')
  bellyMat.color.copy(cssColor('--c-ai-border', '#d9d3fb').lerp(ai, 0.25))
  creaseMat.color.copy(ai)
}

function build(): void {
  const pos3: number[] = []
  const geo = new THREE.BufferGeometry()
  FACES.forEach((f, i) => {
    for (const k of f.tri) pos3.push(...VERTS[k])
    geo.addGroup(i * 3, 3, f.part === 'wing' ? 0 : 1)
  })
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos3, 3))
  geo.computeVertexNormals()
  body.add(new THREE.Mesh(geo, [wingMat, bellyMat]))
  body.add(new THREE.LineSegments(new THREE.EdgesGeometry(geo, 1), creaseMat))
  scene.add(body)
  scene.add(new THREE.HemisphereLight(0xffffff, 0xcfd3e6, 1.5))
  const sun = new THREE.DirectionalLight(0xffffff, 1.9)
  sun.position.set(-1, 0.6, 0.5)
  scene.add(sun)
}

function resize(): void {
  if (!renderer) return
  const w = window.innerWidth
  const h = window.innerHeight
  renderer.setSize(w, h, false)
  camera.left = 0
  camera.right = w
  camera.top = 0
  camera.bottom = -h
  camera.updateProjectionMatrix()
}

function anchorTarget(mode: PlaneMode, el: HTMLElement, t: number): THREE.Vector2 {
  const r = el.getBoundingClientRect()
  const band = Math.min(r.height, 160)
  const cx = r.left + r.width / 2
  const cy = r.top + band / 2
  if (mode !== 'fly') return new THREE.Vector2(cx, cy)
  const ax = Math.min(r.width * 0.22, 190)
  const ay = Math.min(Math.max(band * 0.34, 26), 56)
  const u = path.phase + path.dir * (t - flyStart) * path.speed
  const [px, py] = path.at(u)
  return new THREE.Vector2(cx + ax * px, cy + ay * py)
}

const m4 = new THREE.Matrix4()
const tmp = new THREE.Vector3()
const upTilted = new THREE.Vector3()
const rollQ = new THREE.Quaternion()
const Z = new THREE.Vector3(0, 0, 1)

function frame(now: number): void {
  const t = now / 1000
  const dt = Math.min(t - clockPrev, 0.05)
  clockPrev = t
  const mode = plane.mode
  const w = window.innerWidth
  const h = window.innerHeight

  if (mode === 'leave') {
    const dir = new THREE.Vector2(heading.x, -heading.y)
    if (dir.lengthSq() < 0.01) dir.set(1, -0.3)
    dir.normalize().add(new THREE.Vector2(0.15, -0.35)).normalize()
    vel.addScaledVector(dir, 1600 * dt)
    pos.addScaledVector(vel, dt)
    if (pos.x < -200 || pos.x > w + 200 || pos.y < -200 || pos.y > h + 200) {
      plane.mode = 'hidden'
    }
  } else if (plane.anchor) {
    const target = anchorTarget(mode, plane.anchor, t)
    if (mode === 'rest') {
      target.y += reduceMotion() ? 0 : Math.sin(t * 1.1) * 5
    }
    const k = mode === 'fly' ? 26 : 40
    const c = 2 * Math.sqrt(k)
    const ax = k * (target.x - pos.x) - c * vel.x
    const ay = k * (target.y - pos.y) - c * vel.y
    vel.x += ax * dt
    vel.y += ay * dt
    pos.addScaledVector(vel, dt)
  }

  const speed = vel.length()
  const want = speed > 40 ? tmp.set(vel.x, -vel.y, -0.45 * speed).normalize() : REST_DIR
  heading.lerp(want, 1 - Math.exp(-dt * 6)).normalize()
  const angle = Math.atan2(heading.y, heading.x)
  let dA = angle - lastAngle
  if (dA > Math.PI) dA -= 2 * Math.PI
  if (dA < -Math.PI) dA += 2 * Math.PI
  lastAngle = angle
  const rollTarget = THREE.MathUtils.clamp((dA / Math.max(dt, 1e-3)) * 0.35, -0.8, 0.8)
  roll += (rollTarget - roll) * (1 - Math.exp(-dt * 4))

  const look = mode === 'rest' ? LOOK.rest : LOOK.fly
  const ease = 1 - Math.exp(-dt * 3)
  size += (look.size - size) * ease
  tilt += (look.tilt - tilt) * ease
  body.scale.setScalar(size / PLANE_LENGTH)
  upTilted.set(0, Math.cos(tilt), Math.sin(tilt))

  body.position.set(pos.x, -pos.y, 0)
  m4.lookAt(body.position, tmp.copy(body.position).add(heading), upTilted)
  body.quaternion.setFromRotationMatrix(m4)
  body.quaternion.multiply(rollQ.setFromAxisAngle(Z, -roll))

  renderer?.render(scene, camera)
  if (plane.mode !== 'hidden') raf = requestAnimationFrame(frame)
  else renderer?.clear()
}

function start(prev: PlaneMode, next: PlaneMode): void {
  if (!renderer) return
  if (prev === 'hidden') paint()
  const el = plane.anchor
  if (prev === 'hidden' && el) {
    const r = el.getBoundingClientRect()
    if (next === 'rest') {
      pos.set(r.left + r.width / 2, r.top + Math.min(r.height, 160) / 2)
      vel.set(0, 0)
      heading.copy(REST_DIR)
      size = LOOK.rest.size
      tilt = LOOK.rest.tilt
    } else {
      pos.set(Math.max(r.left - 160, -120), r.top + Math.min(r.height, 160) / 2)
      vel.set(520, 0)
    }
  }
  if (next === 'fly' && prev !== 'fly') {
    flyStart = performance.now() / 1000
    path = pickPath()
  }
  if (next !== 'hidden' && !raf) {
    clockPrev = performance.now() / 1000
    raf = requestAnimationFrame(frame)
  }
}

watch(
  () => plane.mode,
  (next, prev) => {
    if (next === 'hidden') {
      cancelAnimationFrame(raf)
      raf = 0
      renderer?.clear()
      pos.set(-999, -999)
      vel.set(0, 0)
      return
    }
    start(prev, next)
  },
)

onMounted(() => {
  if (!canvas.value) return
  renderer = new THREE.WebGLRenderer({ canvas: canvas.value, antialias: true, alpha: true })
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
  build()
  resize()
  window.addEventListener('resize', resize)
  if (plane.mode !== 'hidden') start('hidden', plane.mode)
})

onBeforeUnmount(() => {
  cancelAnimationFrame(raf)
  window.removeEventListener('resize', resize)
  renderer?.dispose()
})
</script>

<template>
  <canvas ref="canvas" class="plane-stage" aria-hidden="true" />
</template>

<style scoped>
.plane-stage { position: fixed; inset: 0; width: 100vw; height: 100vh; z-index: 30; pointer-events: none; }
</style>
