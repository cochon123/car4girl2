import * as THREE from 'three'

export type Paint = {
  id: string
  name: string
  swatch: string
  color: string
  metalness: number
  roughness: number
  iridescence: number
  sheen?: string
}

export const PAINTS: Paint[] = [
  { id: 'rust', name: 'Burnt orange', swatch: '#c4521f', color: '#b8481a', metalness: 0.45, roughness: 0.32, iridescence: 0 },
  { id: 'sage', name: 'Sage', swatch: '#8b9a7e', color: '#7d8c70', metalness: 0.3, roughness: 0.38, iridescence: 0 },
  { id: 'rose', name: 'Dusty rose', swatch: '#c98a8a', color: '#c07a7c', metalness: 0.4, roughness: 0.34, iridescence: 0.05 },
  { id: 'navy', name: 'Navy', swatch: '#24324f', color: '#1c2a45', metalness: 0.6, roughness: 0.3, iridescence: 0 },
  { id: 'white', name: 'Glacier white', swatch: '#efede8', color: '#e8e6e1', metalness: 0.1, roughness: 0.3, iridescence: 0 },
  { id: 'silver', name: 'Silver', swatch: '#a9adb1', color: '#9ea2a6', metalness: 0.85, roughness: 0.28, iridescence: 0 },
  { id: 'black', name: 'Black', swatch: '#1e1d1c', color: '#141414', metalness: 0.55, roughness: 0.25, iridescence: 0 },
]

export function makePaintMaterial(p: Paint) {
  const m = new THREE.MeshPhysicalMaterial({
    name: 'CarPaint',
    color: new THREE.Color(p.color),
    metalness: p.metalness,
    roughness: p.roughness,
    clearcoat: 1,
    clearcoatRoughness: 0.04,
    iridescence: p.iridescence,
    iridescenceIOR: 1.8,
    iridescenceThicknessRange: [180, 760],
    envMapIntensity: 1.1,
  })
  return m
}

/** Smoothly move a paint material toward a preset (call every frame). */
export function lerpPaint(m: THREE.MeshPhysicalMaterial, p: Paint, k: number) {
  const target = tmp.set(p.color)
  m.color.lerp(target, k)
  m.metalness += (p.metalness - m.metalness) * k
  m.roughness += (p.roughness - m.roughness) * k
  m.iridescence += (p.iridescence - m.iridescence) * k
}

const tmp = new THREE.Color()
