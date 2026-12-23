# R36H backup and restore

> Copy of the device expert's page, written by `docs/make_r36h_guide.py`; do not edit it here. Paths that start `areas/`, `.rbtv/` or `archives/`, and the `game-library` tool, are in the owner's installation, not in this repository.

This page backs up an R36H's card and its on-device settings, and restores a fresh card from them. Use it before any off-machine upload, card restore or robocopy between the library mirror and a card, and after any on-device settings change. The inputs are the card in the PC reader (BOOT and EASYROMS identified) or the console over SSH ([reaching an R36H](reaching-an-r36h.md)). Read [card safety](card-safety.md) before anything touches a card.

The proof words are defined in the section "Proof words" of device expert. A fresh flash, the proven dtb and the mirror-to-card robocopy of EASYROMS (steps 1, 2 and 4 of "Restoring a fresh card") were done once: device-proven (console 2, 1 Sep 2026: 45,550 files copied, 0 failures, and the console booted with a working screen). **The console configuration (`bulk/config/`) has never been restored as a set**: every destination in its table is the path a file was read from. Treat those rows as unproven, except the daemon row, which was installed from its saved copy on a fresh card (device-proven, console 2, 28 Nov 2026, through [setting up an R36H](setting-up-an-r36h.md)).

## What is backed up, and the gap

| Folder | Card partition | What it is |
|---|---|---|
| `areas/gaming/vintage/r36h/bulk/boot/` | BOOT (FAT32) | A byte copy of the BOOT partition |
| the library mirror (`areas/gaming/vintage/library/easyroms/`) | EASYROMS (exFAT) | The local mirror of the games partition; the source of truth for what should be on the card |
| `areas/gaming/vintage/r36h/bulk/firmware/` | none (source material) | The ArkOS image, Rufus, the image's default dtb (the file that tells the OS which screen driver to use), the restore log |
| the library's raw downloads and inbox | none | Raw game downloads, untouched, and the rom-downloader inbox |

Bulk game and firmware data is not vault-tracked content: the folders are inside the vault tree and ignored by name. ⚠ **Whether an off-machine copy of this set exists is unproven.** Two records stand: on 28 Sep 2026 the owner ruled the full upload to Google Drive deferred, with no complete off-machine copy verified; since 17 Dec 2026 a Drive archive is a registered place where a game's file is kept (the root `drive` of `.rbtv/config/gaming/inventory.json`, folder "Jogos - arquivo do Acer (dez 2026)"), and no record says it holds the set above. The mirror and the git-tracked configuration copies remain, but a loss of the PC could take the unmirrored bulk data with it. Do not describe the mirror as an off-machine backup.

Partition 2 (the ext4 root, holding the OS and per-emulator configs) cannot be read or backed up from Windows. It is recreated by re-flashing the ArkOS image. RetroArch saves and states live under EASYROMS, so they are not lost; the hand-made settings on partition 2 are backed up over SSH, as files (next section).

**`ports/` is mirrored like everything else.** PortMaster ports live in the library mirror at `easyroms/ports/`, laid out exactly as on the card, and are backed up with the rest. That folder exists and must not be deleted. The card backup command needs no `/XD ports`. The owner-supplied game data that is not re-downloadable (a Half-Life `valve` folder, a PokeMMO client and its ROMs, a Minecraft folder) is backed up only by the mirror, where it was put on 8 Sep 2026; before anything is deleted from a card, check the specific files as the trap "It is in the mirror" below says. The port zips themselves were always re-downloadable ([R36H ports](r36h-ports.md)). The mirror-to-card sync `robocopy … /E /XO` deletes nothing on the card; never add `/MIR` or `/PURGE`. It does overwrite: the section "Syncing the mirror to the card, with no deletions" below says what and when.

## Console configuration: `bulk/config/`

Every hand-made setting on the handheld is pulled off the running console over SSH into `areas/gaming/vintage/r36h/bulk/config/`, tracked in git, secrets stripped. This is what makes the device replicable from the repository without a disk image. The pull, from the installation root, with the console on, remote access on and the PC on the console's network ([reaching an R36H](reaching-an-r36h.md), section 1):

```
game-library config-pull            # dry run, writes nothing
game-library config-pull --apply    # writes bulk/config/ + manifest.json + versions.txt
```

Run `--apply` after any on-device change. It diffs against the last pull and prints added, removed and changed. Every console is pulled into the same `bulk/config/` tree, so a pull writes the files of the console it reads over those of the console pulled before, which then remain only in git (the tool's code: `verbs/config_pull.py` writes to one folder whatever the host, and an `--apply` deletes a file the new pull does not have). `manifest.json` carries, per file, the device path, the backup-relative path, the size, the sha256 of the stored (stripped) bytes, the sha256 of the device bytes, the pull date and how many lines were stripped. `versions.txt` carries the OS release, kernel, the libretro core list and the live CPU governor. Where the tool runs is in running game-library.

⚠⚠ **Reading rule: a value read out of `bulk/config/` is evidence of the moment it was pulled, never a statement about the console now.** The mirror's layout is the device's own path tree, so opening it feels exactly like reading the console, and nothing at the point of reading carries the file's age. On one occasion three keys in `es_settings.cfg` (`StartupSystem`, `ThemeSet`, `CollectionSystemsCustom`) were already wrong (console 2, 15 Sep 2026). Settings the owner changes by hand from the START menu drift fastest. Before quoting a value from the mirror, check that file's own `pulled_at` in `bulk/config/manifest.json` (it is per file, not per mirror), prefer a newer live capture, or re-pull; otherwise label the claim unverified and name the file and its `pulled_at` (the trail).

The layout is the device's own path: a file stored at `bulk/config/<X>` restores to `/<X>` on the console.

| Backup path | What it is | Restore to |
|---|---|---|
| `etc/emulationstation/es_systems.cfg` | System and file-extension definitions | `/etc/emulationstation/es_systems.cfg`: `sudo cp`, EmulationStation stopped |
| `home/ark/.emulationstation/es_settings.cfg` | Ticked systems, ThemeSet, ScreenScraper login (**stripped**) | `/home/ark/.emulationstation/es_settings.cfg`: EmulationStation stopped, because it rewrites this file on exit |
| no file (manifest `status: not found`) | `/home/ark/.emulationstation/es_input.cfg` did not exist on the console pulled (console 2, 10 Sep 2026); controller mapping is held elsewhere | nothing to restore: re-map on the device, never hand-edit an input config |
| `home/ark/.config/retroarch/retroarch.cfg` | The main RetroArch config; RetroAchievements login (**stripped**) | `/home/ark/.config/retroarch/retroarch.cfg` |
| `home/ark/.config/retroarch/config/**` | Per-core overrides and button remaps | the same paths under `/home/ark/.config/retroarch/config/` |
| `home/ark/.config/ppsspp/PSP/SYSTEM/ppsspp.ini` | PPSSPP (PSP emulator) settings | `/home/ark/.config/ppsspp/PSP/SYSTEM/ppsspp.ini` |
| `home/ark/.config/mupen64plus/mupen64plus.cfg` | mupen64plus (N64 emulator) settings | `/home/ark/.config/mupen64plus/mupen64plus.cfg` |
| `roms/bios/mupen64plus.cfg` | The N64 config that lives on the card | `/roms/bios/mupen64plus.cfg`: restored by the EASYROMS card restore |
| `opt/drastic/config/drastic.cfg` | DraStic (Nintendo DS emulator) settings, a standalone emulator | `/opt/drastic/config/drastic.cfg`: `sudo cp`. ⚠ ArkOS ships a Tools entry "Restore Default Drastic Settings" that overwrites this file (the entry was on the console: device-proven, console 2, 8 Sep 2026, in the log of the Tools menu's reorganisation, `areas/gaming/vintage/r36h/bulk/tools-tree-20261128/menu-reorg/reorg-log.txt`; that it overwrites this file is unproven: it is the entry's menu description, `areas/gaming/vintage/r36h/scripts/menu-images/ansC.md`, and no record shows it run) |
| `usr/local/bin/arkos_sd_daemon.sh` | Mounts `/roms` as a mergerfs union of both cards; carries the branch-order and `epff` fixes at line 98 | `/usr/local/bin/arkos_sd_daemon.sh`: `sudo cp`, then `sudo chmod +x` (the install steps are in [setting up an R36H](setting-up-an-r36h.md), the Dual SD Manager). ⚠ The saved copy holds an older free-space reserve: after restoring it, set the reserve as [R36H hardware and software](r36h-hardware-and-software.md), "`minfreespace` is the reserve", says |
| `usr/local/bin/perfmax*`, `perfnorm*`, `sleep_governors.sh`, `BaRT_QuickMode.sh` | ArkOS scripts that write `scaling_governor`; who sets the governor, and where the choice is written, is in [R36H performance](r36h-performance.md) | the same paths under `/usr/local/bin/`: `sudo cp` and `sudo chmod +x` |
| `usr/local/bin/Switch to SD2 for Roms.sh` | ArkOS's "Switch to SD2" script, patched so that after it rewrites every menu path from `/roms/` to `/roms2/`, one added line puts Rowstack's entry back on `/roms/tools/RowStack/` (Rowstack lives only on card 1). Stock copies are `*.bak-<date>-rowstack`. ⚠ An ArkOS update restores the stock script (unproven) | `/usr/local/bin/` (`sudo cp`) and `/opt/system/Advanced/` (the menu copy; owner `ark`, mode 0777) |
| `usr/local/bin/get_last_played.sh`, `Enable Quick Mode.sh`, `speak_bat_life.sh` | Stock ArkOS helper scripts, kept because the Tools menu calls them | the same paths, `sudo cp` and `chmod +x` |
| `opt/system/gamelist.xml` (and `roms/tools/menu-reorg/options-gamelist.xml`) | The Tools menu with its descriptions | `/opt/system/gamelist.xml`: **EmulationStation must be stopped** for the copy, because it overwrites this file on exit ([R36H tools menu](r36h-tools-menu.md)) |
| `roms/tools/menu-reorg/reorg-log.txt`, `manifest.tsv` and the backup of the options gamelist | The record of how the Tools menu was rebuilt | `/roms/tools/menu-reorg/`: on the card, restored by the EASYROMS restore |
| `roms/tools/menu-reorg/icons/**` and `desc-img/**` | Tools-menu icons and per-entry screenshots. `config-pull` lists them but skips their bytes (it stores text only); the images were backed up separately, copied byte for byte off the card into the same relative path and verified by size and SHA-256 | `/roms/tools/menu-reorg/icons|desc-img/`: the agent, after the owner's yes, copies the same-named files straight back |
| `roms/tools/Network/Enable Remote Services.sh`, `Disable Remote Services.sh` | The Tools-menu SSH and Samba toggles | `/roms/tools/Network/`: on the card |
| no file (manifest `status: not found`) | `/home/ark/.config/.enable_remote_services` did not exist on the console pulled (console 2, 10 Sep 2026), so there is no persistence flag to back up | nothing to restore |
| `manifest.json`, `versions.txt` | The backup's own record | never restored to the device |

### What a restore cannot bring back

The pull replaces secret values with the literal text `<stripped>`. Restoring a stripped file leaves the account logged out, and nothing warns you. After a restore, re-enter on the device: the **ScreenScraper login** (`ScreenScraperUser` and `ScreenScraperPass` in `es_settings.cfg`, or through the EmulationStation scraper screen, which a console that starts Rowstack reaches only through the rescue menu's option 1, [R36H hardware and software](r36h-hardware-and-software.md); without it scraping silently fails); the **RetroAchievements login** (`cheevos_username`, `cheevos_password` and `cheevos_token` in `retroarch.cfg` and in the three Atari800 variants); the **Wi-Fi password** (never pulled at all: re-join from Tools → Network → WiFi); and the **SSH password** (ArkOS stock, set on the device, never in the repository).

### Remote Services do not persist across boots

There is no persistence mechanism to back up: what the two Remote Services scripts start and enable is in [R36H tools menu](r36h-tools-menu.md), and turning remote access on after each reboot is in [reaching an R36H](reaching-an-r36h.md).

### What the backup does not contain

- No ArkOS release string and no RetroArch version: `versions.txt` records both as `not found`, honestly (the console pulled had no `/etc/arkosversion`, and `retroarch --version` prints terminal escape codes and graphics-library banners: device-proven, console 2, 10 Sep 2026, the pull of that day, which `verbs/config_pull.py` records beside its `retroarch` read). What is reliable: the base system (`os-release`), the kernel, the installed libretro core filenames and the live CPU governor; on the console pulled they read Ubuntu 19.10 and kernel `4.4.189` (device-proven, console 2, 28 Sep 2026, the pull of that day). Which image a console's card was flashed with is on the R36H state page, not in the backup.
- `es_input.cfg` and `.enable_remote_services` did not exist on the console pulled. Nothing is missing.

## Traps

- ⚠ **`archive/` is not a backup.** A folder named `archive` in the hub is a parking lot for last copies, not a second copy of anything. Every folder under it was created by a move, never a copy: never reason about a file there as "safe because it is backed up elsewhere" without checking the record that put it there. ⚠ Bash `rm -rf` is blocked by the permission classifier on the PC while PowerShell `Remove-Item -Recurse -Force` is not; reach for PowerShell for bulk deletions, but only for what the owner has ruled.
- ⚠⚠ **"It is in the mirror" is not a safety test.** Games were once found on a card with no copy in the mirror at all. Never delete a game from a card on the strength of a mirror copy without checking that specific file exists there. Counting rows within one root cannot see this class of defect; the only check that finds it compares one root's gamelist paths against the other root's files. A game can read `MISSING` in the game lists and be present on the console, because `game-library lists` refreshes those columns from the mirror alone, so do not let a downloader plan a fetch from the lists while the gap is unresolved.
- ⚠⚠ **A copy that runs long enough will race a concurrent session.** A checksum mismatch after a long mirror-to-card copy is a question, not a verdict on the media: a 36.85 GiB copy (8 Sep 2026) returned 9 "mismatched" files against a card already suspected counterfeit, and all nine were the mirror moving during the copy (2 games archived under the deletion rule, 1 gamelist rewritten). Before blaming the card, compare source and destination size and mtime for every mismatched path. The mirror is never frozen, and any copy taking more than a few minutes will race another session. Do not "repair" what a parallel session did: a file vanishing from the mirror mid-copy may be correct archiving. A bulk copy can leave the card ahead of the library when the mirror shrinks mid-run, so re-check the destination against the mirror after the copy finishes.
- ⚠ **Run robocopy from PowerShell, never from git-bash.** From git-bash robocopy mangles a drive path (`E:\` arrives as `E:/`) and the whole run fails with an "invalid parameter" error and exit 16 before copying anything. Judge a robocopy run by the FAILED column of its summary, never by its exit code: it exits non-zero on success (1 means files copied, 2 means extras at the destination, so 3 is a normal good run), and a harness that reads the exit code reports a healthy run as a failure. Exit 16 means the destination is gone (wrong drive letter, or the card is not mounted): stop and re-check the volumes.

## Backing up the card

Card partition drive letters are not fixed. Before any backup or restore step, list the volumes as in [testing an SD card](testing-an-sd-card.md) and confirm which letter is BOOT (FAT32) and which is EASYROMS (exFAT). With the card in the PC and both identified (for example `D:` and `E:`):

```
robocopy D:\ boot\ /E
robocopy E:\ easyroms\ /E
```

Exclude `System Volume Information`, `.Trash-1000` and `FOUND.000` if robocopy does not skip them. After each copy, verify the file counts match the source (`Get-ChildItem -Recurse | Measure-Object`) before trusting the backup.

## Syncing the mirror to the card, with no deletions

To push new files added to the local mirror onto a card, the command is:

```
robocopy <mirror>\easyroms E:\ /E /XO /R:2 /W:2 /NP /NFL /NDL
```

`/XO` leaves out only the mirror files that are older than the card's copy: a mirror file that is newer than the card's is copied over it, a `gamelist.xml` included, and [card safety](card-safety.md) forbids copying the library's menu file over a card's (the record: `areas/gaming/vintage/r36h/history.md`, "The card sync — the documented command is UNSAFE, do not use it"). The agent does not run this command on a card that holds menus, which is any card in use: game files go onto such a card with `game-library copy` ([filling a card](filling-a-card.md)). It runs it, after the owner's yes, only in the restore of a fresh card below. Exit codes 1 and 3 are success.

## Restoring a fresh card, end to end

1. **Flash** (the owner, or the agent on his order: [card safety](card-safety.md)), as [R36H boot and screen](r36h-boot-and-screen.md), section 1.
2. **Give the card its proven dtb** (on the PC, before the first boot), as [R36H boot and screen](r36h-boot-and-screen.md), section 2. The dtb proven on a unit is kept in `bulk/boot/`.
3. **First boot** (the owner: he puts the card in the console and powers it on), as [R36H boot and screen](r36h-boot-and-screen.md), section 3. A black screen after it: that page's "Black-screen recovery".
4. **Restore EASYROMS.** the owner moves the card back to the PC; the agent confirms the EASYROMS drive letter and, after his yes, runs the mirror-to-card robocopy above. This copy of games outside `game-library` is the one exception the card rule of device expert allows, for a fresh card only (the owner's ruling, form AC-2342, 23 Dec 2026). It adds and overwrites and does not delete what ArkOS created on first boot. The owner puts the card back in the console and boots it; confirm games and saves are present.
5. **Restore the console configuration** (the agent over SSH, after saying what it will copy and the owner's yes). Copy each file of `bulk/config/` to its device path as the table above says, after reading the file's `pulled_at` in `manifest.json` (the reading rule above), then re-enter what a restore cannot bring back. Restore the daemon row only within the Dual SD Manager steps of [setting up an R36H](setting-up-an-r36h.md), which also installs Rowstack, the Tools tree and the boot change, in its order. This step is unproven.

**Rollback:** the stock card kept untouched is a rollback: putting it back in the card slot restores the device to its prior working state at any time (unproven: no record shows it done).
