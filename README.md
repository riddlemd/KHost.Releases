# KHost.Releases

Data that [KHost](https://github.com/riddlemd/KHost) fetches at runtime, published apart from the app so it can change without a KHost release. One file per kind of data, at the root.

| File | What it is | Read by |
|---|---|---|
| [`plugins.json`](plugins.json) | Every published release of every listed plugin | A host's **Plugins → Available** tab |

## How hosts read it

- Raw from `main` (KHost's default `PluginCatalog:Url`), so **a merge to `main` is live for every host**. GitHub's raw CDN caches for about 5 minutes.
- Only when the Available tab opens. A failed fetch keeps the host's cached copy.
- Anonymously, so everything listed must download without signing in.

## `plugins.json`

KHost's `PluginCatalog` model is the format's authority; [`tools/validate.py`](tools/validate.py) checks what it and the installer require.

- `schemaVersion`: a value a host does not know makes it reject the whole file.
- Per plugin: `id` (the manifest's id), `name`, `author`, `description`, `repository`, `capabilities`.
- Per release: `version`, `contractsVersion` (the oldest KHost contracts it needs, as semver, read from the zip's `.deps.json`, or, for a content-only plugin with no entry assembly, 1.2.0 when it ships only themes and 1.4.0 when it ships Sound Board sounds; absent on releases listed before contracts 1.0), `apiVersion` (the legacy plugin API number, for hosts predating `contractsVersion`), `url` (https zip), `sha256`, `sizeBytes`, and `rid` (`win`/`macos`/`linux`, absent when it runs anywhere).

A host on contracts 1.0 or later runs a release whose requirement has its own major and is no newer than its contracts (a 0.61.x requirement counts as major 1); with no `contractsVersion`, `apiVersion` 8 means 0.61.0 and anything else is not for it. An older host reads only `apiVersion` and runs it from its `MinimumVersion` to its `CurrentVersion`, so `apiVersion` is 8 for a 0.61.x requirement and 9 for anything newer, which those hosts refuse. Either way a host installs, per plugin, the highest `version` it runs for its platform. So **releases are never removed**: older hosts keep finding the newest build they can run.

Plugins run inside the host unsandboxed, so this file is their trust root. A host installs only an https download matching its `sha256`, refuses zips with escaping entries, and refuses a payload whose id does not match or whose required contracts it lacks.

## Adding a release

1. Publish the plugin's GitHub release: public repo, tag `vX.Y.Z` matching the manifest, zip attached.
2. From a KHost checkout:

   ```bash
   dotnet run --project tools/KHost.CatalogSync -- riddlemd/KHost.Plugins.Chromecast
   dotnet run --project tools/KHost.CatalogSync -- riddlemd/KHost.Plugins.Spotify --rid win --asset KHost.Plugins.Spotify-1.0.0-win.zip
   ```

   It downloads anonymously, hashes, cross-checks GitHub's digest, reads the contracts requirement from the zip's `.deps.json` and writes the entry into this checkout (`--catalog <path>` otherwise; `--tag`, `--capabilities` as needed).
3. `python3 tools/validate.py plugins.json`, then commit.

Never type a hash, size, `contractsVersion` or `apiVersion` by hand.

## Checks

`.github/workflows/validate.yml` runs `validate.py` on push, PR, weekly and on demand. It fails on a shape a host would reject, on any release whose anonymous download, hash or size is wrong, on a zip whose manifest or `.deps.json` disagrees with its listing, and on an `apiVersion` that is not 8 for a 0.61.x `contractsVersion` and 9 otherwise. It warns when a plugin has no release KHost `main` can run (judged by `main`'s `ContractsVersion` once it is 1.0 or later, else by its `PluginApi` range). `--offline` checks shape only. `python3 -m unittest discover tools` tests the zip checks without the network.
