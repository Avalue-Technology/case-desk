import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { dirname, resolve } from 'node:path'
import { transformSync } from 'esbuild'
import { baseCompile as compile } from '@intlify/message-compiler'

const here = dirname(fileURLToPath(import.meta.url))
const FILES = ['zh-TW.ts', 'en.ts'].map((f) => resolve(here, '../src/locales', f))

async function load(file) {
  const js = transformSync(readFileSync(file, 'utf8'), { loader: 'ts', format: 'esm' }).code
  const url = 'data:text/javascript;base64,' + Buffer.from(js).toString('base64')
  return (await import(url)).default
}

function* leaves(node, path = []) {
  for (const [k, v] of Object.entries(node)) {
    if (typeof v === 'string') yield [[...path, k].join('.'), v]
    else if (v && typeof v === 'object') yield* leaves(v, [...path, k])
  }
}

let bad = 0
let n = 0
for (const file of FILES) {
  const dict = await load(file)
  for (const [key, msg] of leaves(dict)) {
    n += 1
    const errs = []
    try {
      compile(msg, { onError: (e) => errs.push(e.message) })
    } catch (e) {
      errs.push(e.message)
    }
    if (errs.length) {
      bad += 1
      console.log(`  ✗ ${file.split('/locales/')[1]}  ${key}`)
      console.log(`      ${JSON.stringify(msg)}`)
      for (const e of errs) console.log(`      ${e}`)
      if (msg.split('|').some((part) => !part.trim())) {
        console.log('      → 半形 | 是複數分界。要當分隔號用全形 ｜ 或 ·')
      }
    }
  }
}
console.log(bad ? `字典自檢：${n} 句，${bad} 句編不出來` : `字典自檢：${n} 句全部通過`)
process.exit(bad ? 1 : 0)
