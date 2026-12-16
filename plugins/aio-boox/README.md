# aio-boox

Push books and documents to an Onyx BOOX e-reader, and manage the account's push list, library, and notes, straight from the terminal. Talks to the BOOX cloud API directly through a zero-dependency Node CLI (`boox.mjs`). No web UI, no send2boox email, no BooxDrop Wi-Fi.

## What it does

`send-book` performs the same steps the web app does: upload the file to Aliyun OSS, write a `digital_content` document into the device's sync channel, then bump that document to a new Sync Gateway revision, which the online device's replication picks up and downloads (`saveAndPush` follows as a best-effort server-side record). `repush` re-delivers a file already on the cloud without re-uploading it. Other subcommands list or remove push-list items, list/remove/restore library books and notes, and show device online status.

## Requirements

- Node.js (the CLI uses built-ins only, no npm install)
- A BOOX cloud account. Authentication is a long-lived JWT read from the `BOOX_TOKEN` environment variable, or from the file named by `BOOX_TOKEN_FILE`.
- The target device must be online at push time for delivery to complete.
- Region: the US cloud (`push.boox.com`) is verified. Other regions need `BOOX_HOST` plus `BOOX_OSS_BUCKET` / `BOOX_OSS_ENDPOINT` for uploads; see SKILL.md.

## Install

```bash
/plugin install aio-boox@aiocean-plugins
```

## Usage

```bash
B="${CLAUDE_PLUGIN_ROOT}/skills/aio-boox/scripts/boox.mjs"
node $B whoami                 # logged-in account + storage
node $B device                 # registered devices + online status
node $B send-book book.epub    # upload + deliver to the device
node $B repush book.epub       # re-deliver after the device comes online
node $B list-push 20           # items in the device Push List
node $B get-notes 20           # synced notes
```

Example prompts:

- "Gửi cuốn `dune.epub` lên BOOX của tôi."
- "Is my BOOX online? Show the push list."
- "List the notes synced from my BOOX and remove the one named 'draft'."

Removal commands (`remove`, `remove-book`, `remove-note`) dry-run by default and print what they would delete; add `--yes` to execute. Deletes are permanent by default; pass `--soft` where supported (books, notes) to use the recycle bin.

## Layout

```
skills/aio-boox/
├── SKILL.md            # subcommands, auth, delivery caveats
└── scripts/boox.mjs    # self-contained CLI
```
