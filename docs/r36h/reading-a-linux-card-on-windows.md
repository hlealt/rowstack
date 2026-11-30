# Reading a Linux card on Windows

> Copy of the device expert's page, written by `docs/make_r36h_guide.py`; do not edit it here. Paths that start `areas/`, `.rbtv/` or `archives/`, and the `game-library` tool, are in the owner's installation, not in this repository.

This page lists or copies files out of the Linux (ext4) partition of a Recalbox or ArkOS card that sits in a Windows PC's reader. The inputs are the card's label and size, whether you need a listing or a copy, and an elevated shell. For a copy, also the manifest of files. If the card is not identified by label and size, stop and identify it first (see [testing an SD card](testing-an-sd-card.md) and [card safety](card-safety.md)).

Windows has no ext4 driver, and the card is read-only in both directions from Windows: nothing can be written back to that partition this way. A "card 1 to card 2" content move on such a card still needs a Linux machine or the card's own operating system. The two scripts below are for the Pi 3's card, in `areas/gaming/vintage/pi-3/scripts/`; the method is the same for an ArkOS card.

The proof words are in [device expert](README.md#proof-words). What is read from a card on the PC is PC-proven, not device-proven.

Do not try Windows Explorer, `wsl --mount` (it refuses USB card readers with `HCS/0x8007000f`, even elevated) or any write to the card. Windows will offer to format the Linux partition when the card is inserted: always click **Cancel**. The only method that works is a pure-Python ext4 reader over the raw device.

## Steps, in this order

1. **Identify the disk and the partition offset, every time.** With the card attached, run `Get-Disk` and `Get-Partition` and read the byte offset of the partition you need from the output. Never reuse an offset from an earlier session or from a device page: it is per card and per image, and a wrong offset reads garbage without an error. Confirm the disk by size and label, never by drive letter. These two commands only read; what an agent may run against a card is in [card safety](card-safety.md).
2. **Install the reader**: `pip install ext4` (version 1.4.1) into the folder the scripts point at (`%TEMP%\ext4lib`). Check that the import works before touching the device.
3. **Set `DEV` and `OFFSET`** at the top of the script you are about to run. `DEV` looks like `\\.\PhysicalDrive2`; `OFFSET` comes from step 1. Re-read both values once before running.
4. **Run the script elevated.** Raw device access needs administrator rights, and an unelevated run fails with Access Denied and proves nothing.
   - To list the tree: `sdlist.py <output.tsv> [maxdepth]` walks the ext4 partition and writes the whole tree to a TSV (`D` or `F`, path, size).
   - To copy files out: `sdextract.py [manifest.json]` copies every file listed in a JSON manifest of `{src, dest, size}` entries, with a progress log and a size check per file. Check the log for size mismatches before treating the copy as done.
5. **Budget the time before a copy.** Throughput is about 2 MB/s, so a 19 GB copy takes roughly two and a half hours. If the copy will outlive the session, write that on the device's state page with the log path and how to resume.
6. **Record in the same turn.** Outputs go to the device hub's `bulk/` folder (for the Pi 3, `areas/gaming/vintage/pi-3/bulk/`), never into vault-tracked content. Rewrite the state page with what was read or copied, and file a memory entry for any trap hit (see keeping the device records).

## Traps

- ⚠ Windows raw-device reads must be 4 KB-sector-aligned. Both scripts wrap the device in a class that rounds every read to 4 KB; removing that wrapper makes reads fail with no useful error. The reader also needs `SEEK_END` to learn the partition size: `ext4.Volume` refuses to seek without it.
- ⚠ A wrong `OFFSET` does not error. It reads the wrong partition or garbage. Step 1 is not optional.
- ⚠ An ext4 directory entry's `name` is a fixed 255-byte field. Decode `dirent.name[:dirent.name_len]`, or filenames come back with trailing garbage bytes. This once silently classified a game as neither owned nor missing.
- ⚠ Bulk outputs are not vault content: `bulk/` only.
- On an ArkOS card the same read-only route answers what a plain file check on the FAT partitions cannot see: the active theme (`ThemeSet`), the live Tools menu at `/opt/system/gamelist.xml` and the folder-to-menu mapping in `es_systems.cfg`. The script for it is `areas/gaming/vintage/r36h/scripts/probes/read_console_gamelists.py` (run elevated, read-only). When the console is on the network, reading these over SSH is simpler: see [reaching an R36H](reaching-an-r36h.md).
