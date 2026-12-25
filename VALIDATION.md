# V2 validation — 2026-12-25

## Source and compatibility
- Based on the original saved Beary Cute Image Automation Kit (v1) and the repository structure screenshot. No independently authenticated inspection of the current remote workflow was performed.
- Inspected the actual historical Phase 1 deployment archive's images.d9e449e5260a.mjs and Worker /api/image-config handler. Both accept the V2 Raw GitHub manifest endpoint; the image loader accepts same-origin .webp URLs, relative or absolute, without requiring "lossless" filenames. It retains original fallback. Current deployed R5 has not been reopened or tested yet.
- An offline Node test imported that historical loader, loaded V2 sample manifest through a mocked fetch, and verified all five sample entries resolved thumbnail, catalogue and main photo URLs correctly with actual-width srcset and original fallback.
- Workflow references checkout v6 and setup-python v6, documented official actions releases/usage:
  https://docs.github.com/en/actions/tutorials/create-actions/create-a-javascript-action
  https://github.com/actions/setup-python/releases/tag/v6.0.0
  Pillow 13.0.0: https://pypi.org/project/pillow/13.0.0/

## Local automated regression tests
30 tests passed on Python 3.12.16 / Pillow 13.0.0. They include canonical URL validation, inventory-independent read-only discovery, incremental generation, retry limits, original reuse, source replacement, checksum repair, alpha/ICC, safe storage pause, storage projection, retirement/reactivation, quarantine/explicit cleanup, path and symlink protection, preview coverage counters, export, and hard V2 repo guard.

## Five approved sample photos (local fixture, no network)
- Referenced: 5; generated entries: 5; failures: 0; pending: 0; warnings: none.
- 10 local generated WebPs (two per source). All five 1254 px source originals were directly reused as the 1280-tier URL.
- Generated image bytes: 513,862 (~502 KiB). Public tree including manifest and aggregate health: 521,030 bytes (~509 KiB).
- Previous visually compared lossless derivatives at the same three tiers totaled 8,454,118 bytes. Compared with that sample baseline, V2 stores approximately 93.9% fewer derivative bytes. The previous comparison used ImageMagick; the actual V2 run uses Pillow, same quality targets and Lanczos resizing, slight codec differences are possible. This is a five-photo result, not a forecast for all catalogue photos. The V2 originals remain stored in their existing source repository.
- Second fixture scan: 0 attempted downloads; coverage remained complete.

## Pending — required before production
- Confirm V2 workflow uploads correctly, permissions, dependency installation, real public catalogue and original image retrieval.
- Finish all catalogue batches and measure actual complete catalogue storage, including new Git history.
- Verify public manifest and sample derivative URLs, current deployed R5 Preview, responsive images and fallback, compare real mobile/desktop, verify a newly published product syncs.
- Approve Preview before any Production configuration change. No Cloudflare, Google Sheets, original image repository, production deployment or prior derivatives library has been changed by this kit preparation.
