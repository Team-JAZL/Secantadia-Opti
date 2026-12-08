# MathLive 0.109.2

Vendored without modification from https://registry.npmjs.org/mathlive/-/mathlive-0.109.2.tgz:

- `mathlive.min.mjs`: browser ES module with embedded component styles.
- `fonts/`: all 20 upstream WOFF2 fonts, loaded by MathLive's font loader.
- `LICENSE.txt`: upstream MIT license.
- `package.json`: version and upstream metadata; no installation is performed from this file.

The adapter imports this exact path and sets `MathfieldElement.fontsDirectory` to this local fonts directory. It sets `soundsDirectory` and `computeEngine` to `null`; sound files and Compute Engine are not required. There are no runtime CDN requests or unpinned dependencies.

APIs were checked against this package's `types/mathfield-element.d.ts`, `types/core-types.d.ts`, `types/options.d.ts`, the public guides at https://mathlive.io/mathfield/, and the versioned source at https://github.com/arnog/mathlive/tree/v0.109.2/src/public.

To upgrade, choose an explicit version, review its API changes, replace the module and complete fonts directory together, preserve its license, update the adapter's import/font paths and rerun the focused and existing browser checks. Do not edit the minified vendor module.
