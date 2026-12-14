# PoP Mobile Browser

[This website](https://popruns.github.io/pop-mobile-browser/) is an independent archival catalogue of Prince of Persia Java ME builds, featuring detailed metadata and the option to run JARs in a browser using freej2me-web and CheerpJ.

**No Prince of Persia game JAR files are included in this repository or hosted by the website.** Players supply their own matching JARs.

## Play a game

1. Open the [website](https://popruns.github.io/pop-mobile-browser/), select a game and a JAR build, and click *Play*. If the build is already stored in your browser cache, it can launch directly.
2. Otherwise, click *Find JAR on the J2ME index* to look up that build on [the J2ME search index](https://toca-1.github.io/new-j2me-software-archive-search/), then use *Choose JAR file...* to import your downloaded file.

The emulator automatically selects a supported phone profile and loads per-build compatibility settings from the research database (see below).

## Start a local preview

Requirements: Python 3.10+ and a current browser. Run `python3 server.py` on Linux/macOS, or `py -3 .\server.py` on Windows. Then open <http://127.0.0.1:8000/>. To use a local collection of JAR files, append `--jar-dir '/PATH/TO/YOUR/JAR-collection'` to the command.

## Repository layout

- `assets/jar-library.js`, `sw-jar.js`: SHA-256 verification, browser caching, and byte-range handling
- `assets/popruns-theme.css`: maps this site's colours and fonts onto the shared [PoPRuns](https://popruns.github.io/) theme (see below)
- `catalogue.html`, `assets/app.js`, `assets/site.css`: build catalogue and player controls
- `data/catalogue.json`: game/build metadata and gameplay classifications
- `docs/EMULATOR_SOURCE.md`: emulator source, dependency versions, build provenance, and MIDI details
- `identify.html`, `assets/identify.*`: JAR identification by file, CRC32 or SHA-256, with matching catalogue entries and speedrun leaderboard links
- `index.html`, `assets/home.*`: game selection gallery
- `PoP Java Games (2026 database).xlsm`: research database containing build metadata, gameplay classifications, and compatibility notes
- `server.py`: optional local preview and verified local-JAR serving
- `tests/`: automated regression checks
- `tools/build_pages.py`, `.github/workflows/pages.yml`: static GitHub Pages build and deployment
- `tools/generate_fm_soundfont.py`: source generator for the replacement MIDI sound bank
- `tools/import_pop_workbook.py`: catalogue regeneration from the research database
- `tools/rebuild_emulator.py`: rebuilds the pinned Java emulator with the consolidated compatibility patch, validates display presets, and refreshes runtime metadata
- `vendor/freej2me-web/web/`: reduced emulator runtime (not the complete upstream source checkout)

## Shared PoPRuns header and footer

The navbar, footer and colour theme come from the main [PoPRuns site](https://github.com/PoPRuns/popruns.github.io) (`static/theme.css`, `static/components.css`, `static/js/navbar.js` and `static/js/footer.js`), loaded from `https://popruns.github.io/static/`. A change there reaches this site without a deployment here. This site adds its own credits to the footer through `slot="extra"`, and `assets/popruns-theme.css` maps its colours and fonts onto the shared theme.

The pages need a network connection even in a local preview for this reason. The navbar and footer links point to the main site wherever this site is served from.

## Update the site's data

The site's catalogue is generated from the [research database](PoP%20Java%20Games%20%282026%20database%29.xlsm). After updating the workbook, regenerate the catalogue by running the following command from the repository root (requires openpyxl; install via `sudo apt install python3-openpyxl`):

```
python3 tools/import_pop_workbook.py \
  "PoP Java Games (2026 database).xlsm" \
  data/catalogue.json
```

### Per-build compatibility settings

The catalogue importer recognizes the following directives in columns R, S, and T (`Notes (general)`, `Notes (gameplay)` and `Notes #2 (gameplay)`) of the spreadsheet, and automatically applies the corresponding settings to individual builds:

| Directive | Effect |
|---|---|
| `Unplayable` | Marks the build as unplayable and hides it from the catalogue by default |
| `Limit FPS to 15` / `... to 30` / `... to 60` | Limits the emulator to 15/30/60 FPS |
| `Queue repaint calls` | Enables queued repaint handling for rendering compatibility |
| `Sleep on thread yield` | Replaces `Thread.yield()` calls in instrumented game classes with a 1 ms sleep to mitigate performance issues |
| `rotate` / `Rotate: on` | Enables native screen rotation without swapping the requested canvas dimensions |
| `rotate & swap` | Enables native rotation and swaps the recorded width and height before closest-fit canvas selection |
| `Phone type: Nokia` | Overrides automatic phone profile selection (supported values: Nokia, Siemens, Motorola, SonyEricsson, LG) |

Directives are case-insensitive and can be combined using semicolons or line breaks, for example: "Limit FPS to 15; Queue repaint calls; Phone type: Nokia". For further technical information, see [Emulator source and build documentation](docs/EMULATOR_SOURCE.md).

## Emulator source and licensing

The site uses [FreeJ2ME-Web](https://github.com/zb3/freej2me-web) and [CheerpJ](https://cheerpj.com/). Source code, build instructions, licenses and credits are available here:

- [Emulator source and build documentation](docs/EMULATOR_SOURCE.md)
- [Third-party notices and credits](THIRD_PARTY_NOTICES.md)
- [GPL-3.0 license for original PoP Mobile code](LICENSE)

The Prince of Persia games and associated intellectual property belong to their respective rights holders. This is an independent archival and research project, without affiliation or endorsement.

## Usage of AI

Parts of this project were developed with substantial ChatGPT assistance and have not all been reviewed line by line. While the site's content and functionality have been tested, correct operation is not guaranteed for every file, browser, or configuration.
