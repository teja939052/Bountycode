# Compiler runtime offload — do not rebuild
Scope: BountyForge compiler packages only, not entire Windows drive, not BountyOps. Keep existing runtime/official grading contracts. No deployment or local deletion from the cloud session.

## Account gate
On 2026-12-29 connected Cloudflare API lists no Workers or Pages projects and R2 returned HTTP 403 code 10042 ("Please enable R2 through the Cloudflare Dashboard"). This conflicts with earlier repository deployment evidence. Do not enable billing/create a duplicate deployment, overwrite any immutable versions, or delete local packages on that evidence alone. From the actual Windows checkout run:
```powershell
npx wrangler whoami
npx wrangler r2 bucket list
npx wrangler deployments list --config compiler-browser/runtime-worker/wrangler.toml
git status --short --branch
git worktree list
```
Confirm the authenticated account, actual Worker HTTPS origin, bucket and current production/staging pins from deployed configuration. Do not print credentials. If the correct Cloudflare project cannot be found, retain all original artifacts and report the blocker.

## Local discovery (read-only first)
Inspect the actual compiler build roots including D:\Project-Fremen if present, Downloads compiler archives, project worktrees, Rust target/cache, npm and Docker build cache. Report exact full paths, sizes and free disk space. Skip junctions/reparse points; never recursively delete whole user profile, drive, Docker volumes, WSL distributions, git worktrees or untracked source. Search for runtime-inventory.json; verify each unique candidate with `node compiler-browser/verify-package.mjs "<package-directory>"`. Get inventory SHA-256 (including original bytes). Identify duplicates by inventory and asset hashes, not directory names. Keep source, scripts, lockfiles, upstream commits/notices, unique patches, evidence, uncommitted work and rollback pins.

## Store only useful bytes
Use existing configured bucket `bountycode-compiler-packages` and Worker `bountycode-compiler-runtime` after verifying the account and names. R2 is binary storage; Worker is a small delivery layer, not a large build machine. Runtime origin remains isolated from authenticated application. Browser practice only; authoritative submissions stay server-side.

Use the existing immutable `versions/<inventory-sha256>/<asset-path>` structure and explicit overlay resolver. The same hash must never be overwritten with different bytes. Verify each required object; upload missing approved runtime artifacts only, preserving correct content-type, source licensing and exact hash. Use the existing overlay chain where applicable; if restoring an overlay, verify its full resolved inventory. For an individual missing file use pinned Wrangler with `r2 object put <bucket>/<key> --file <file> --remote` after checking current CLI help and metadata; do not blindly sync 60–70 GB. Archive irreplaceable local source/patches/evidence separately in private storage only if needed, with a checksum and tested retrieval, without credentials or private student data. Never expose backup archives through a public Worker. Rebuild caches and redundant copies are not runtime assets; don't upload them. Ask before incurring new storage/compute charges.

## Restore and cleanup gate
From git checkout, on a separate disk or cloud builder if local space is low:
```powershell
node --test compiler-browser/fetch-runtime-package.test.mjs
node compiler-browser/fetch-runtime-package.mjs "<verified-https-worker-origin>" "<inventory-sha256>" "<new-empty-destination-path>"
node compiler-browser/verify-package.mjs "<new-empty-destination-path>"
```
Restore checks pinned inventory digest, individual asset length and digest, safe paths, bounded download, and only exposes the output directory on complete success. Mock tests do not validate actual R2 or browser runtime. Run four-language smoke using the real allowed application origin and exact version as supported by the deployed bridge. Keep historical deployment pins. Confirm official grading unaffected. The release candidate still requires physical-device, security/licensing and integration acceptance; do not claim full certification.

Once the exact remote package or private backup has been re-downloaded and checked, list only verified redundant local directories, sizes, survivor/backup location and restoration command. Remove exact approved redundant compiler build paths only; do not remove unique sources or user data. Report actual disk space recovered, remaining local footprint and remote inventory hashes. No destructive cleanup if receipt is missing. Offload future runtime builds to a separate CI/cloud builder; use existing immutable remote packages for frontend development, lazy-select language runtime, and no local Clang/JVM/Python rebuild for UI work.
