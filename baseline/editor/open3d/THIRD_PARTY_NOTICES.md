# Open3DBuilds components in Xel

The Studio, Canvas and 3D world code and their styles and markup are adapted from [Open3DBuilds](https://github.com/limin112/Open3DBuilds/tree/1086cc4c4dc6f7a3936d0eb2235c5d1f3f8c191e/skills/open3dbuilds/assets). The upstream Apache 2.0 [license](LICENSE) and [notice](NOTICE) are retained. The source headers mark local modifications.

Xel bundles [Three.js](https://github.com/mrdoob/three.js), [cannon-es](https://github.com/pmndrs/cannon-es) and [fflate](https://github.com/101arrowz/fflate) through the pinned editor lockfile. Their MIT license texts are included in EDITOR-LICENSES.txt along with the Open3DBuilds notices. The upstream precompiled viewer bundle, hosting service and command runners are excluded.

The [adapter](bridge.js) connects the interfaces to Xel through structured project data and panel-only mesh transfers. The Open3DBuilds controls share the existing project store, CAD worker and manufacturing workflow.
