import { staticBindings } from './bindings.mjs';
import { build } from 'esbuild';
import { readFileSync, writeFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
const dir = 'node_modules/occt-import-js/dist/';
const script = staticBindings(readFileSync(dir + 'occt-import-js.js', 'utf8').replaceAll('\r\n', '\n'));
writeFileSync('../build/occt.wasm.gz', gzipSync(readFileSync(dir + 'occt-import-js.wasm'), { level: 9 }));
writeFileSync(
  '../build/sections.wasm.gz',
  gzipSync(readFileSync('node_modules/manifold-3d/manifold.wasm'), { level: 9 }),
);
for (const name of ['occt.wasm.gz','sections.wasm.gz']) writeFileSync('../native/'+name,readFileSync('../build/'+name));
const notices = [
  'Local feature recognition and surface fitting. See native/recognition.json and native/engines.go for archive pins.',
  'Quiddity 0.7.7 (Apache-2.0) https://github.com/pzfreo/quiddity',
  'mesh2cad 0.44.0 (MIT) https://github.com/emirmrkaljevic/mesh2cad',
  'trimesh 5.2.6 (MIT) https://github.com/mikedh/trimesh and Rtree 1.4.1 (MIT) https://github.com/Toblerity/rtree',
  'SurfaceCraft 0.4.0 (MIT or Apache-2.0) https://github.com/d0pawlus/SurfaceCraft',
  readFileSync('open3d/NOTICE', 'utf8'),
  readFileSync('open3d/THIRD_PARTY_NOTICES.md', 'utf8'),
  readFileSync('open3d/LICENSE', 'utf8'),
  'Manifold 3.3.2, Apache-2.0. https://github.com/elalish/manifold',
  'Local editor components. See editor/package-lock.json for exact dependency versions.',
  'occt-import-js 0.0.23 and Open CASCADE are distributed under their respective LGPL terms.',
  'The unmodified STEP reader is replaceable. Rebuild the editor with a matching module and glue script.',
  'Source and build instructions: https://github.com/kovacsv/occt-import-js and https://github.com/Open-Cascade-SAS/OCCT',
  'The editor build script is in https://github.com/ManethonSega/Xel-3D-Studio/tree/main/editor',
];
for (const file of [
  'manifold-3d/LICENSE',
  'three/LICENSE',
  'cannon-es/LICENSE',
  'fflate/LICENSE',
  'dxf-parser/LICENSE',
  'loglevel/LICENSE-MIT',
  'occt-import-js/dist/license.occt-import-js.txt',
  'occt-import-js/dist/license.occt.txt',
]) {
  notices.push(file, readFileSync('node_modules/' + file, 'utf8'));
}
writeFileSync('../build/EDITOR-LICENSES.txt', notices.join('\n\n').replaceAll('\r\n', '\n'));
await build({
  loader: { '.svg': 'text', '.txt': 'text', '.html': 'text', '.css': 'text' },
  plugins: [{
    name: 'browser-wasm-bindings',
    setup(builder) {
      builder.onLoad({filter: /[\\/]manifold\.js$/}, ({path}) => ({
        contents: staticBindings(readFileSync(path, 'utf8'), true), loader: 'js',
      }));
    },
  }],
  entryPoints: ['index.js'],
  bundle: true,
  external: ['module'],
  define: { 'import.meta.url': JSON.stringify('file:///manifold.js') },
  format: 'iife',
  minify: true,
  charset: 'ascii',
  banner: { js: script },
  outfile: '../native/bundle.gen.js',
});
if (/<\/script/i.test(readFileSync('../native/bundle.gen.js', 'utf8'))) throw Error('Unsafe script boundary');
