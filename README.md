# webOS binary add-on builder for Kodi

First milestone: reproduce the locally successful `pvr.hts` build for Kodi 22 Beta 1 on a native GitHub ARM64 runner.

## Why this layout

- Kodi, toolchain release and add-on API are pinned in `config/piers.env`.
- The workflow publishes an artifact only; it does not publish a Kodi repository yet.
- Only tarballs and ccache are cached initially. The first green build records real disk usage before larger caches or a GHCR builder image are introduced.
- Every ZIP is accompanied by `NEEDED` output, SHA-256 checksums and a provenance JSON file.

## Start

1. Create a public GitHub repository.
2. Copy these files into it and push `main`.
3. Open **Actions → Build pvr.hts for webOS → Run workflow**.
4. Download the artifact and test it with the Kodi build matching the pinned commit.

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
pvr.hts-22.9.1-22.0-beta1-webos.zip
```

Install that inner ZIP in Kodi without extracting it. The workflow verifies automatically that `pvr.hts.so` and its versioned link are stored as Unix symlinks.

To inspect the links after extracting the inner ZIP on macOS, do not use only `find -type f`, because that excludes symlinks. Use:

```bash
find pvr.hts -maxdepth 1 -type l -exec ls -l {} +
```
