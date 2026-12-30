import type { IconName } from './icons'

export type RoleKey = 'ae' | 'rma'

export type FeatureId = 'aeReview' | 'aeNew' | 'aeUpdate' | 'aeWeekly' | 'aeReport' | 'rmaSearch'

export interface Feature {
  id: FeatureId
  path: string
  icon: IconName
}

export interface Role {
  key: RoleKey
  features: Feature[]
}

export const ROLES: Role[] = [
  {
    key: 'ae',
    features: [{ id: 'aeReview', path: '/ae/review', icon: 'search' }],
  },
  {
    key: 'rma',
    features: [{ id: 'rmaSearch', path: '/rma/search', icon: 'box' }],
  },
]

export const PLANNED: Feature[] = [
  { id: 'aeNew', path: '/ae/new', icon: 'plus' },
  { id: 'aeUpdate', path: '/ae/update', icon: 'edit' },
  { id: 'aeWeekly', path: '/ae/weekly', icon: 'calendar' },
  { id: 'aeReport', path: '/ae/report', icon: 'chart' },
]

export function findFeature(path: string): { role: Role; feature: Feature } | null {
  for (const role of ROLES) {
    const feature = role.features.find((f) => f.path === path)
    if (feature) return { role, feature }
  }
  return null
}
