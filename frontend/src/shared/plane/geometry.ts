const BLENDER: [number, number, number][] = [
  [1.2, 0, 0],
  [-1.0, 0, 0],
  [-1.0, 0.75, 0.08],
  [-1.0, -0.75, 0.08],
  [-1.0, 0.015, -0.32],
  [-1.0, -0.015, -0.32],
  [-0.2, 0.48, 0.05],
  [-0.2, -0.48, 0.05],
]

export const VERTS: [number, number, number][] = BLENDER.map(([x, y, z]) => [-y, z, -x])

export const FACES: { tri: [number, number, number]; part: 'wing' | 'belly' }[] = [
  { tri: [0, 6, 2], part: 'wing' },
  { tri: [0, 2, 1], part: 'wing' },
  { tri: [0, 1, 3], part: 'wing' },
  { tri: [0, 3, 7], part: 'wing' },
  { tri: [0, 4, 1], part: 'belly' },
  { tri: [0, 1, 5], part: 'belly' },
]

export const PLANE_LENGTH = 2.2
