---
name: aio-boox
description: |
  Push books/docs and read notes from an Onyx BOOX e-reader account (push.boox.com) WITHOUT the
  web UI, via the self-contained `boox.mjs` CLI. send-book uploads the file to Aliyun OSS, writes a
  digital_content doc into the device's MESSAGE sync channel, then delivers it by bumping that doc
  to a new Sync Gateway revision (what the device's replication downloads); saveAndPush is a
  best-effort extra. Also re-delivers (repush), lists/removes push-list items, lists/removes/restores
  library books and notes, and shows device online status. Auth = long-lived JWT via BOOX_TOKEN env
  or a token file. Use when the user wants to send a book or document to their BOOX, check whether
  the BOOX is online, or manage the BOOX cloud push list, library or notes. Not for send2boox
  email-push or local Wi-Fi BooxDrop.
when_to_use: boox, onyx boox, /boox, send to boox, send book to my boox, push file to boox, push epub to boox, push pdf to boox, boox push list, boox online, boox device status, boox notes, get notes from boox, boox library, remove pushed file, repush boox, gửi sách lên boox, đẩy epub sang máy đọc, xem push list boox, lấy note từ boox, xoá file đã push
argument-hint: "<file to push, or subcommand like list-push / get-notes / device>"
effort: medium
---

# boox — Onyx BOOX cloud CLI (API-direct)

Send a book/doc to your BOOX device, or read its synced notes, straight
from the terminal — no browser, no BooxDrop WiFi, no send2boox email. Wraps `boox.mjs`
(Node built-ins only, zero npm deps).

```bash
B="${CLAUDE_PLUGIN_ROOT}/skills/aio-boox/scripts/boox.mjs"
node $B whoami                    # logged-in account + storage
node $B device                    # registered devices + online status

node $B send-book <file>          # upload + push a book/doc to your device(s)
node $B repush <name-substr>      # re-deliver a file already on the cloud: fresh OSS url + doc revision bump (no re-upload)
node $B list-push [n]             # items in the device Push List
node $B remove <name-substr>      # delete push-list item(s) — permanent (no recycle bin); dry-run unless --yes

node $B list-books [n]            # active books in the cloud Library
node $B remove-book <substr>      # delete book(s);  default HARD/permanent;  --soft = recycle
node $B restore-book <substr>     # restore book(s) from recycle bin

node $B get-notes [n]             # active notes
node $B remove-note <substr>      # delete note(s)/folder(s); default HARD; --soft = recycle
node $B restore-note <substr>     # restore note(s) from recycle bin
```

`send-book` lands the file in **BOOX device → Apps → Transfer (互传) → Push List**.
Name collisions auto-dedup (`foo.epub` → `foo(1).epub`), same as the web app.

### Delivery = a new doc revision, and the device must be ONLINE to pick it up

What reaches the device is the **Sync Gateway revision bump** of the `digital_content` doc
(`check:false` + fresh `updatedAt`): the new change on the `<uid>-MESSAGE` channel is what the
device's live replication pulls and downloads. This is what the web app's "Re-push" button does.
`saveAndPush` runs afterwards as a best-effort server-side registration; a `warn:` from it is
non-fatal and is **not** the reason a file failed to arrive.

The real failure mode is **timing**: if the device is offline/asleep when you send (the
`device` command's online flag is unreliable — check `last login`; a stale login means it
is not actually connected), the file lands correctly in the cloud push list but the device's
replication is not running, so it does **not** auto-download. It just sits in the list.

**Fix — don't re-upload, just `repush`:** once the device is on (open the Transfer app so it
logs into Onyx), run `repush <name-substr>`. It re-signs a fresh presigned OSS URL (old ones
expire) and bumps the doc to a new revision, so the now-online device downloads the file already
on the cloud. Same OSS object, no re-upload.
So: `device` looks stale → `send-book` anyway → tell the user to wake the device → `repush`.

## Deleting (read the model — book & note status are inverse)

| Surface | Active | Soft-delete (recycle) | Hard / permanent |
|---|---|---|---|
| **Push list** (MESSAGE) | — | *(no recycle bin)* | `remove` → SG `DELETE` + `push/message/batchDelete` (matches every item whose name contains the substring, including RSS `webpage_content` items) |
| **Book** (READER_LIBRARY, `modeType=4`) | `status=0` | `status=1` | `_deleted:true` on metadata + annotations/bookmarks/collections |
| **Note** (NOTE_TREE tree doc) | `status=1, enabled=true` | `status=0, enabled=false` | `_deleted:true` on tree doc + page-record (`commitId`) docs |

- **`remove-book` / `remove-note` default to HARD (permanent)**. Add `--soft` for the recycle bin (restorable via `restore-*`).
- **`remove`, `remove-book` and `remove-note` are all dry-run by default** — they print what would be deleted; add `--yes` to execute. Show the user the matched list before re-running with `--yes`. Hard delete is irreversible.
- `remove-note` expands a matched **folder** to its descendants (recursive). Hard note-delete tombstones the SG docs; the OSS handwriting resources under `<uid>/<noteId>` are left orphaned (harmless storage, not reclaimed).
- Books in Library carry a device path (`idString=/storage/...`), not an OSS object — there's **no `cloudFiles` DELETE endpoint** (`/api/1/cloudFiles` is GET-only); book deletion is the SG `removeMetadata` / `deleteMetadataAndRelated` path.
- **Sync Gateway `_changes` lags a few seconds** behind a write. Writes (`_bulk_docs`) are immediate, but a `list`/`restore` run *instantly* after a delete may read a stale view — wait a moment or re-run.

## Auth

- **JWT** read from `BOOX_TOKEN` env, else the file at `BOOX_TOKEN_FILE`
  (default `~/.config/boox/token`, honoring `XDG_CONFIG_HOME`). Long-lived (~6 months). It is the value of
  `localStorage.token` on push.boox.com — re-grab from a logged-in browser when it expires.
- **Sync Gateway** session cookie is fetched on demand from `/api/1/users/syncToken`
  (the script handles this; no separate secret).
- Region: only **US** (`https://push.boox.com`, OSS bucket `onyx-cloud-us` in `oss-us-west-1`) is verified.
  `BOOX_HOST` switches the REST + Sync Gateway host (CN: `https://send2boox.com`), but file upload
  (`send-book`, `repush` URL signing) also needs the region's OSS bucket: set `BOOX_OSS_BUCKET` and
  `BOOX_OSS_ENDPOINT` (e.g. `oss-cn-<region>.aliyuncs.com`). The CN bucket name is not known to this
  skill — read it from a network capture of the CN web app; do not guess. Read-only and delete
  commands only need `BOOX_HOST`.

## How it works (verified end-to-end against the live system)

Onyx splits state across three backends (US region shown):

| Concern | Mechanism |
|---|---|
| Account / config / push-notify | REST `…/api/1/*`, header `Authorization: Bearer <JWT>` |
| Books, notes, push-list, screensavers | **Couchbase Sync Gateway** at `…/neocloud` (one shared bucket), cookie `SyncGatewaySession`. Per-user/per-type docs isolated by **channel**: `<uid>-MESSAGE` (push list), `<uid>-NOTE_TREE` (notes). Read via `_changes?filter=sync_gateway/bychannel&channels=<ch>`, paged with `since=last_seq` until a short page — never `_all_docs` (the bucket spans all users and times out). |
| File bytes | **Aliyun OSS** bucket `onyx-cloud-us` (`oss-us-west-1`). Temp STS creds from `/api/1/config/stss` (~30 min TTL). Object key = `<uid>/push/<id>.<ext>`. |

**send-book is 4 steps** (mirrors the web app — confirmed by intercepting a real push):

1. `GET /api/1/config/stss` → STS creds → **PUT** file to OSS (`onyx-cloud-us.oss-us-west-1.aliyuncs.com/<uid>/push/<id>.<ext>`). Signed with OSS V1 (HMAC-SHA1) — implemented in pure Node `crypto`, no `ali-oss` dep.
2. **PUT** a `digital_content` doc into `/neocloud/<guid>` (channel `<uid>-MESSAGE`). The `content` field is a JSON string holding `storage.<ext>.oss.{key,url,size}`. This is what makes the file appear in the device Push List.
3. **Deliver**: `POST /neocloud/_bulk_docs` the same doc with `check:false` + fresh `updatedAt` → new revision → new channel change → the online device downloads it. This is the step that reaches the device.
4. `POST /api/1/push/saveAndPush` `{data:{resourceKey,bucket:"onyx-cloud",resourceType,…}, cbMsg:{id,rev}}` — best-effort server-side push record; failure only warns.

`repush` = re-sign the OSS URL in the doc's `content`, then steps 3 + 4 (no re-upload).
`remove` reverses 2 + 4: `DELETE /neocloud/<id>?rev=<rev>` + `POST /api/1/push/message/batchDelete {ids}`.

## Notes on scope

- **get-notes** reads the `NOTE_TREE` channel. Note pages are handwriting/record docs
  (`recordType`, `recordFilePath`); the human-named entries carry `title`. Read-only — this
  skill does not yet write notes back.
- **PushRead** in the web app is an RSS-subscription feature (`webpage_content` docs in the
  MESSAGE channel), not a one-shot URL push. Out of scope here.
- All write operations hit a real device. `send-book`, `repush` and every delete mutate the
  cloud + device; run deletes without `--yes` first and confirm the matched list with the user.
