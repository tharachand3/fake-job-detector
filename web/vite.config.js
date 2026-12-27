import { createHash } from 'node:crypto'
import { readFileSync } from 'node:fs'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Writes sw.js into the build with the list of files to save on the phone.
// Vite gives each built file a new name when it changes, so the list can only
// be made after the build.
function serviceWorker() {
  return {
    name: 'service-worker',
    apply: 'build',
    generateBundle(_, bundle) {
      // Vietnamese letters and the big icons are left out. The page never uses them,
      // and the phone fetches the icons itself when someone installs the app.
      const files = Object.keys(bundle).filter((name) => !/\.map$|^index\.html$|vietnamese/.test(name))
      const publicFiles = ['manifest.webmanifest', 'icon.svg', 'icon-192.png']
      const appFiles = [...files, ...publicFiles].map((name) => `/${name}`).sort()
      const template = readFileSync(new URL('./sw/sw.js', import.meta.url), 'utf8')
      // A new version whenever any saved file changes, so phones fetch it again.
      const hash = createHash('sha256').update(template)
      hash.update(readFileSync(new URL('./index.html', import.meta.url)))
      for (const name of files) hash.update(bundle[name].code ?? bundle[name].source)
      for (const name of publicFiles) hash.update(readFileSync(new URL(`./public/${name}`, import.meta.url)))
      const version = hash.digest('hex').slice(0, 12)
      const source = template
        .replace('__VERSION__', JSON.stringify(version))
        .replace('__APP_FILES__', JSON.stringify(appFiles))
      this.emitFile({ type: 'asset', fileName: 'sw.js', source })
    },
  }
}

export default defineConfig({
  plugins: [react(), serviceWorker()],
  server: {
    // Pass API calls on to FastAPI, so the browser sees one address.
    proxy: { '/api': 'http://127.0.0.1:8000' },
    // The page reads its accuracy numbers from ../reports/rounds.json.
    fs: { allow: ['..'] },
  },
})
