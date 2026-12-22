// WhiteNoise negotiates .gz for these public, content-hashed assets.
import { readdir, readFile, writeFile } from 'node:fs/promises'
import { gzipSync } from 'node:zlib'

const assets = new URL('./dist/assets/', import.meta.url)
for (const name of await readdir(assets)) {
  if (!/\.(js|css)$/.test(name)) continue
  const bytes = await readFile(new URL(name, assets))
  const gzip = gzipSync(bytes, {level: 9})
  if (gzip.length < bytes.length) await writeFile(new URL(name + '.gz', assets), gzip)
}
