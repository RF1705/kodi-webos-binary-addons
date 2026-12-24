# webOS binary add-on builder for Kodi

Build the Tvheadend HTSP client (`pvr.hts`) for Kodi 22 Piers on webOS using a native GitHub ARM64 runner. The active target is Kodi 22.0 RC2 (`21.90.902`), matching the version currently listed by the webOS Homebrew Channel.

The previous Beta 1 build passed CI. RC2 must pass CI and be tested in Kodi before compatibility is confirmed.

## Why this layout

- Kodi, toolchain release and add-on API are pinned in `config/piers.env`.
- The workflow publishes an artifact only; it does not publish a Kodi repository yet.
- Only tarballs and ccache are cached initially. The first green build records real disk usage before larger caches or a GHCR builder image are introduced.
- Every ZIP is accompanied by `NEEDED` output, SHA-256 checksums and a provenance JSON file.

## Start

1. Open **Actions → Build pvr.hts for webOS → Run workflow** (configuration changes on `main` also trigger builds).
2. Download the artifact from a successful run and extract the outer bundle.
3. In Kodi, enable unknown sources if necessary, then choose Add-ons → Install from zip file and select the inner `pvr.hts` ZIP.
4. Enable and configure Tvheadend HTSP Client with your server address and credentials. Test live TV and recordings.

No Kodi IPK replacement or projector-specific package is required for the add-on itself. Projector playback is not yet verified.

## Reproducibility note

The toolchain release is pinned by tag and URL. Before treating builds as releases, add a committed SHA-256 for the toolchain archive and verify it in the workflow. The first successful Actions run is intentionally used to validate the asset URL and measure disk usage.

## Next milestones

1. Green reproducible `pvr.hts` artifact.
2. Add toolchain checksum verification and build tests.
3. Publish versioned GitHub Releases.
4. Generate `addons.xml` and deploy a Kodi repository through GitHub Pages.
5. Add a build matrix for selected PVR/inputstream add-ons.
6. Consider a GHCR builder image only after real cache and disk measurements are known.

## Downloaded Actions artifact

The file downloaded from GitHub Actions is an outer **build bundle**. Extract it once. It contains diagnostics and one inner ZIP such as:

```text
pvr.hts-<addon-version>-22.0-rc2-webos.zip
```

Install that inner ZIP in Kodi without extracting it. The workflow verifies automatically that `pvr.hts.so` and its versioned link are stored as Unix symlinks.

To inspect the links after extracting the inner ZIP on macOS, do not use only `find -type f`, because that excludes symlinks. Use:

```bash
find pvr.hts -maxdepth 1 -type l -exec ls -l {} +
```
