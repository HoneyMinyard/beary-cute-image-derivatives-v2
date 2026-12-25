# Beary Cute Image Automation V2

**Preview-first migration kit. Upload only to `HoneyMinyard/beary-cute-image-derivatives-v2`.** The old image library and website remain untouched. This is a standalone image automation repository, not a Cloudflare deployment ZIP.

## What changes

The existing public catalogue endpoint (`https://thebearycuteph.pages.dev/api/catalog`) remains the read-only source of product photo references. Continue uploading your photos to `HoneyMinyard/TBC-Images-Dump` and entering their existing URLs in the Google Sheets SKU Master. Nothing about that routine changes. No Google account, service-account key, spreadsheet credential, or Cloudflare token is required in this repository.

| Longest edge | Policy |
|---|---|
| 320 px | WebP Q85 |
| 640 px | WebP Q90 |
| 1280 px | WebP Q95 unless the supported original is already a WebP at most 1280 px, its URL ends in lowercase .webp, and its original bytes are no larger than the Q95 encode. Then the manifest references the original URL directly; no high-resolution duplicate is stored. |

No version is upscaled or cropped. Orientation is baked into generated assets, ICC profiles are retained, and alpha is preserved. Lossy encoding does change some decoded RGB pixels; the customer-facing quality settings were approved after visual comparison of five real product photos. The source originals are never rewritten.

The manifest retains version 1 with the original source URL as each key and the three responsive tiers. The saved Phase 1 loader accepts relative WebP paths and the original's absolute Raw GitHub .webp URL, since both use the same HTTPS origin. Current deployed R5 must still be checked in Preview.

The repository guard is exact: workflow runs only on public `HoneyMinyard/beary-cute-image-derivatives-v2` (not the old derivative library or the original image repository). The CLI guard checks GITHUB_REPOSITORY when run in Actions. Only the public/control outputs in this V2 repository are committed. The workflow uses its built-in short-lived repository-scoped GITHUB_TOKEN; do not create a personal token.

## Setup — only the new V2 repository

1. Extract the ZIP. Open the extracted folder and upload the files and folders **inside** it to the root of `beary-cute-image-derivatives-v2`. Do not upload the ZIP itself or the wrapper folder.
2. Verify the GitHub root shows `.github`, `tests`, `.gitignore`, `config.json`, `encoder.py`, `sync_images.py`, `requirements.txt`, `README.md`, and `VALIDATION.md`. Verify the workflow appears at exactly `.github/workflows/optimize-images.yml`. Replace the default README if prompted. No image library is bundled; do not copy public/control folders from V1.
3. Open Settings → Actions → General in V2. Enable Actions if needed, allow the referenced GitHub actions, and set **Workflow permissions → Read and write permissions** if applicable (the workflow also explicitly requests contents: write). Save. No pull-request creation/approval permission is needed.
4. Open V2's Actions tab → **Optimize product images (V2)** → Run workflow → `main` and mode `sync`. Leave **confirm_delete** unchecked. The first run is a real read-only catalogue scan and image generation into V2, not a website deployment.
5. Wait for the job to finish. Open the job, expand **Sync or maintain derivatives**, and read the JSON report. Look at `failed`, `deferred`, `warnings`, `pendingReferencedImages`, `originalFullSizeEntries`, `imageFiles`, and `publicBytes`.
6. The workflow handles up to 48 source downloads per run, with retry and time/storage budgets; a catalogue of around 261 references will require at least six healthy initial batches if all remain referenced. You can run sync manually again **after** the previous run finishes, or wait for the scheduled job (planned hourly, but scheduling can be delayed). Do not change Cloudflare yet.
7. Only when `pendingReferencedImages: 0`, `failed: 0`, `warnings: []` and `readyForPreview: true`, verify that `public/manifest.json` and the image files are fetchable. Compare storage against V1's current report. If a job fails or pauses, do not delete anything: report its summary and inspect health.json. The old live image library keeps working.

## Later — preview verification and rollback

**Do NOT perform the following until V2 coverage and health have been confirmed.** Do not change Production while testing.

Expected V2 manifest URL (verify in the repository by using Raw):
```
https://raw.githubusercontent.com/HoneyMinyard/beary-cute-image-derivatives-v2/refs/heads/main/public/manifest.json
```

Old manifest URL (rollback):
```
https://raw.githubusercontent.com/HoneyMinyard/beary-cute-image-derivatives/refs/heads/main/public/manifest.json
```

Preview only: in the existing Cloudflare Pages project, change **Preview** text variable `PRODUCT_IMAGE_MANIFEST_URL` to the verified V2 URL. Keep `GOOGLE_SERVICE_ACCOUNT_JSON` and other configuration unchanged. If the active Preview deployment does not pick up the configuration, create/redeploy the current approved Preview build using the existing workflow; do not use an older ZIP. Check `https://phase1.thebearycuteph.pages.dev/api/image-config` for the expected V2 URL. If branch/project names differ, stop and confirm the exact deployment.

Open the preview catalogue in an incognito window. Check cards, photos, product gallery and thumbnail sizes, full-resolution image, selection between sizes, discount filters, cart quantities, enquiry and mobile layout. In browser Network, inspect file URLs and statuses. Optimized 320/640/1280 requests (when generated) should use the V2 repository; a suitable full-resolution original should use TBC-Images-Dump. A fallback should work if a derivative is missing. Compare product/inventory results to Production, and verify a naturally added new product becomes optimized without a site deployment or Sheets changes beyond normal operation.

Production must remain on V1 until explicitly approved. At cutover only the Production manifest configuration should change if the current deployed loader supports V2. Record existing configuration and deployment first. Keep V1 workflow and images available during the observation period. If there is any issue, restore the V1 URL in the affected environment and reactivate the current approved deployment configuration as needed. Verify the URL and image requests. Do not retire V1 until the rollback window and a separate approval. No force-push or deletion of original source files.

## Maintenance and capacity

- Normal runs preserve all valid image entries, repair missing/corrupt local derivatives, discover new sources, and recheck current bytes periodically (configured 24 hours, not a guaranteed schedule).
- Public storage warning 600 MiB; stop 750 MiB. Local Git history warning 700 MiB; stop 900 MiB. These are configurable project safeguards, not GitHub's limits. Max 5,000 local derivative files and 128 MiB new image bytes per run, with time and retry limits. Storage limits are checked before publishing new images. Never raise them blindly.
- New code does not import prior Git history. V2 still accumulates its own history over time. Deleting files from the current Git tree does NOT erase historical blobs. A future archival/storage migration may still be needed.
- For changed source bytes, content-addressed paths change. If a source disappears from valid scans for at least 30 days and at least three scans, it is retired; original images are never removed. Old generated files remain quarantined for at least 30 days. A large catalogue drop pauses retirement/deletion. Actual cleanup is manual and requires the confirmed checkbox; never use cleanup when debugging initial setup. Cleanup applies only to managed V2 local files, not the original URL references.
- `public/health.json` contains aggregate counts, no customer or private spreadsheet data. `coveredReferencedImages` counts current catalogue sources with all valid local files and verified manifest metadata. `pendingReferencedImages` counts the remaining sources. `originalFullSizeEntries` is the count of current entries that reuse an original instead of storing a third file. `readyForPreview` means full current reference coverage and no failures or warnings for that run; it does not replace browser verification.
- The existing source catalogue is requested in read-only mode; the actual remote GitHub files and V2 Actions permissions have not been tested in this local preparation.
- The GitHub workflow uses checkout v6 and setup-python v6, with Python 3.12 and Pillow 13.0.0 pinned. Local tests used Python 3.12 and Pillow 13.0.0. Dependencies are not a perpetual maintenance guarantee: review updates and rerun tests.

### Local validation / portable export
```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python sync_images.py --mode export --export-to exports/new
```
Export is for an existing generated V2 library. It copies managed derivatives, verifies digests and writes the manifest last. Absolute original photo URLs intentionally remain references; the export is not a complete backup of original product photos. If serving from a non-Raw-GitHub origin in future, update and test the manifest/source allowlists in the website first.

Read VALIDATION.md for the offline test results and remaining deployment checks.
