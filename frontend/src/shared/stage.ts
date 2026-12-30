const ZH: Record<string, string> = {
  Open: '立案',
  Closed: '結案',
  'Handling on AE': 'AE 處理中',
  'Handling on PM': 'PM 處理中',
  'Handling on QA': 'QA 處理中',
  'Handling on SW RD': 'SW RD 處理中',
  'Handling by Customer': '客戶處理中',
  'Handling by Vender': '供應商處理中',
  'Pending on AE': '等 AE',
  'Pending on PM': '等 PM 決定',
  'Pending on QA': '等 QA',
  'Pending on SW RD': '等 SW RD',
  'Pending on waiting Customer reply': '等客戶回覆',
}

const EN: Record<string, string> = {
  Open: 'Open',
  Closed: 'Closed',
  'Handling on AE': 'AE handling',
  'Handling on PM': 'PM handling',
  'Handling on QA': 'QA handling',
  'Handling on SW RD': 'SW RD handling',
  'Handling by Customer': 'Customer handling',
  'Handling by Vender': 'Supplier handling',
  'Pending on AE': 'Waiting: AE',
  'Pending on PM': 'Waiting: PM',
  'Pending on QA': 'Waiting: QA',
  'Pending on SW RD': 'Waiting: SW RD',
  'Pending on waiting Customer reply': 'Waiting: customer',
}

export function stageLabel(status: string, lang: string): string {
  return (lang === 'en' ? EN[status] : ZH[status]) ?? status
}

export type StageGroup = 'open' | 'handling' | 'pending'

export function stageGroup(status: string): StageGroup {
  if (status.startsWith('Pending')) return 'pending'
  if (status.startsWith('Handling')) return 'handling'
  return 'open'
}
