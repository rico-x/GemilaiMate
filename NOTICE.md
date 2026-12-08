# Attribution and modification notice

GemilaiMate is derived from **GaggiMate**, by **jniebuhr and the GaggiMate contributors**: https://github.com/jniebuhr/gaggimate. The original project's README specifies CC BY-NC-SA 4.0: https://creativecommons.org/licenses/by-nc-sa/4.0/.

**Gemilai adaptation, carrier design and maintenance: Rico-X.** Current project: https://github.com/Rico-X/GemilaiMate.

This adaptation adds the Gemilai 3007Z carrier, shield and Compact boards, their production files and documentation for the official GaggiMate controller firmware. The display firmware is developed in https://github.com/rico-x/GemilaiMate-Firmware. It is not endorsed by the original authors. Shield and Compact have been tested on a low-voltage bench; validation in the coffee machine remains pending.

Compact Shield hardware adaptation: Rico-X. ESP32-S3 module, USB, regulator and logic connections follow the cited manufacturers' pin tables and design guidance; all sources and package choices are recorded in `hardware/shield-compact/sources.json`. KiCad footprints and 3D models are derived from the KiCad library contributors' libraries, CC BY-SA 4.0 with the KiCad libraries exception: https://www.kicad.org/libraries/license/. Local modifications include assembly marking layers, the WROOM thermal drills and custom nominal socket/SSOP layouts. Simplified daughterboard envelopes are project-authored visual aids, not manufacturer CAD or measured clone models.
