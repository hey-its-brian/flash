# flash

One web page to install any of my ESP32 firmwares: pick a firmware, pick a board, click INSTALL. It runs in the browser over USB with [ESP Web Tools](https://esphome.github.io/esp-web-tools/), so there is no toolchain to set up.

The page owns no firmware source. Each firmware lives in its own repository and publishes its own releases; this site is the front door.

## How it works

`catalog.json` lists the boards and the firmware. Each firmware has one build per board it supports, and every build ends up pointing at an ESP Web Tools manifest. The page reads the catalog, lets either picker narrow the other, loads the chosen manifest to show its version, and hands it to the install button.

A build is one of two kinds:

| Kind | In `catalog.json` | Where the image is served from | When a new release appears |
|---|---|---|---|
| Linked | `"manifest": "https://..."` | The firmware repository's own GitHub Pages site | Immediately, with nothing to do here |
| Hosted | `"release": { "repo": "owner/name", "asset": "pattern" }` | This site (the build downloads the latest release image) | At the next build of this site (daily, or run by hand) |

Linked is the better fit when the firmware repository already deploys a flasher page. Hosted covers repositories that only publish release assets, which a browser cannot fetch from another origin, and private repositories whose firmware should be installable without opening the source.

A link such as `https://hey-its-brian.github.io/flash/#rf-sentinel/cyd28` opens with that pair already chosen, which is handy in a README.

## Add a firmware or a board

1. Add the board under `hardware` if it is new: a name, a one-line detail, the `chipFamily` exactly as ESP Web Tools spells it (`ESP32`, `ESP32-S3`, `ESP32-C5`, `ESP32-P4` and so on), what the port shows up as, and what to do when no port appears.
2. Add the firmware under `firmware`, or add a build to an existing one. Use `role` when one firmware has different parts on different boards (a node and a host, for example).
3. The image must be a single full image flashed at offset 0, the `*-full.bin` that the release workflows already produce.

For a hosted build from a private repository, store a token that can read its releases as the `FLASH_RELEASES_TOKEN` secret.

## Build and preview locally

Needs Python 3, the GitHub CLI and npm.

```sh
npm pack esp-web-tools@10.4.0 --silent && tar xzf esp-web-tools-10.4.0.tgz
python3 tools/build_site.py _site --ewt package/dist/web
python3 -m http.server 8765 --bind 127.0.0.1 --directory _site
```

Then open http://localhost:8765 in Chrome or Edge. Web Serial works on `localhost`, so a board can be flashed from the local build.

## Deploy

`.github/workflows/pages.yml` builds the site and deploys it to GitHub Pages on every push to `main`, once a day, and on demand from the Actions tab. ESP Web Tools is pinned to a version and checked against npm's published integrity hash before it is bundled.

## Layout

```
catalog.json            boards, firmware and their builds
web/index.html          the page
tools/build_site.py     assembles _site/ from the catalog
.github/workflows/      the Pages deploy
```
