# GemilaiMate licensing and attribution

## Hardware and documentation

Rico-X independently designed the Gemilai 3007Z Carrier, Shield, Compact and NTC tap boards. The [MIT License](LICENSE.md) covers the original hardware designs, schematics, layouts, manufacturing files, enclosure, scripts and documentation by Rico-X in this revision. It also permits making, modifying and selling boards and enclosures based on those designs. Keep the copyright and permission notice with copies or substantial portions of the design files.

## Firmware and earlier revisions

The boards support [GaggiMate](https://github.com/jniebuhr/gaggimate) by jniebuhr and the GaggiMate contributors. Project checks read controller profiles from a separate firmware checkout. The board designs are independent of the firmware. No endorsement by the GaggiMate authors is implied.

[GemilaiMate-Firmware](https://github.com/rico-x/GemilaiMate-Firmware) is a separate fork of GaggiMate. Its [CC BY-NC-SA 4.0 license](https://github.com/rico-x/GemilaiMate-Firmware/blob/gemilaimate/LICENSE.md) remains in effect. The MIT grant does not cover firmware or other material from GaggiMate.

Earlier commits included a firmware tree, removed in [1bd4e54](https://github.com/rico-x/GemilaiMate/commit/1bd4e54bb7e87739ac48e91688f9504abb20efb7). When using historical snapshots, refer to the license and notices distributed with each revision. This change preserves existing grants.

## KiCad and third-party materials

Library symbols, footprints and 3D models from the KiCad library contributors retain [CC BY-SA 4.0 with the KiCad libraries exception](LICENSES/KiCad.md). The exception applies to electronic designs and their generated files. When redistributing the library data as a collection, including modified parts, retain its license and attribution.

The [Compact source list](hardware/shield-compact/sources.json) documents the manufacturer pin tables, package choices and reference designs used for the ESP32-S3, USB, regulator and logic connections. Local library changes include assembly marking layers, WROOM thermal drills and custom nominal socket and SSOP layouts. The [3D model notes](hardware/shield-compact/3D-MODELS.md) identify the project-created module envelopes and USB-C model.

Other third-party material retains its own copyright notices and license terms.
