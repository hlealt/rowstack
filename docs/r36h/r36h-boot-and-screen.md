# R36H boot and screen

> Copy of the device expert's page, written by `docs/make_r36h_guide.py`; do not edit it here. Paths that start `areas/`, `.rbtv/` or `archives/`, and the `game-library` tool, are in the owner's installation, not in this repository.

This page flashes ArkOS onto an R36H's card 1, gives it the right screen driver, brings it through its first boot and recovers a black screen. It also records what is known of the boot splash, which worked on one card and crashed on another. The inputs are the target card (checked by label and size), the unit's own stock card if it came with one, and the image. If the screen stays black after a flash, start at "Black-screen recovery". The rest of a new console's setup is in [setting up an R36H](setting-up-an-r36h.md). When the console boots and a game does not start, this is not the page: the checks are in [Emulators on the R36H](r36h-emulators.md).

Read [card safety](card-safety.md) before anything touches a card. The proof words are defined in the section "Proof words" of device expert.

## The device

Card 1, the OS and boot card, goes in the slot TF1; TF2 holds a second games card. The rest of the hardware is in [R36H hardware and software](r36h-hardware-and-software.md). Which cards work in TF2, and the check to run on each card, are in [setting up an R36H](setting-up-an-r36h.md), section 4; what a failing card shows is in [R36H hardware and software](r36h-hardware-and-software.md).

## Firmware options

| Lineage | Maintainer | Status | Notes |
|---|---|---|---|
| ArkOS 2.0 R3XS | AeolusUX | Repository archived June 2026 | Same OS family as the R36H stock card: existing games, saves and BIOS drop in unchanged. Superseded by dArkOS but the lowest-risk path for a device already running stock ArkOS, since the stock `.dtb` (screen driver file) and the kernel, initrd and rootfs UUID line up. Repository: `https://github.com/AeolusUX/ArkOS-R3XS` |
| dArkOSRE-R36 | southoz | Actively maintained, latest build 03082026 | R36H boards HL-R36H-V20 and V21 are listed as beta. A different `.dtb` workflow: run `SELECT MODEL` on the BOOT partition from Windows and enter the exact motherboard ID printed on the PCB. Do not copy the old `boot.ini` when using dArkOS (the rootfs UUID differs). Repository: `https://github.com/southoz/dArkOSRE-R36`, wiki: `https://github.com/southoz/dArkOSRE-R36/wiki/Firmware-Installation` |
| XNL guides | XNL | Reference material | The install guide and panel-checker reference used for research; not a firmware source |

The status and notes of each row come from its repository and are unproven here. The one lineage run on a console is ArkOS 2.0 R3XS, as the MultiPanel image below: device-proven (console 2, 1 Sep 2026 and 28 Nov 2026).

The MultiPanel image is `ArkOS_R35S-R36S_v2.0_11072025_MultiPanel.img.xz` (2.53 GB compressed, about 7.95 GB raw). It supports Panel Picker mode (below).

A fresh flash plus a restore is the standard path, not a raw clone of the stock card. A raw clone would preserve everything but is not used: Windows cannot grow an exFAT partition and ArkOS has no built-in resize for a cloned card, so a third-party partition tool would be needed to use the new card's full capacity, adding more moving parts than a fresh flash (unproven: the record of 1 Sep 2026 states it and names no source).

## Flashing tools

| Tool | Result |
|---|---|
| Rufus (portable) | Works with the unpacked `.img` (PC-proven, 28 Nov 2026; the card then booted on console 2). With the `.img.xz` it worked on 1 Sep 2026 and silently failed on 28 Nov 2026 (Rufus 4.15p gave no error, then START said there was no image): unpack first |
| Win32 Disk Imager | Works, but needs the image extracted first (`tar -xf file.img.xz` works on Windows 11). Unproven: no record shows it used |
| Balena Etcher | Known to fail on this device (per the dArkOS wiki; unproven here). Avoid |

## 1. Flash card 1

1. **Only the target card connected.** Take every other card out of the readers.
2. **Start Rufus** (the owner, or the agent on his order). It asks for administrator rights. The command returns at once with no output, and the Rufus window and the administrator prompt may open behind the terminal.
3. **Device**: the target card, checked by label and size. **Boot selection → SELECT** the image. If the file picker shows only `.iso` files, set its file-type box to **All files** to pick the `.img`. The fallback if Rufus still refuses the `.img` is Win32 Disk Imager.
   - ⚠ Unpack the `.img.xz` first and select the `.img`. Unpacking also tests the file, because the xz checksum is checked: `python -X utf8 -I -c "import lzma,shutil; shutil.copyfileobj(lzma.open(r'<path>.img.xz'), open(r'<out>.img','wb'), 16<<20)"` (112 s on one PC). The image kept in the hub's `bulk/firmware/` folder is the place to start from: `areas/gaming/vintage/r36h/bulk/firmware/`. That folder is ignored by git, so it exists only on the machine it was downloaded to; when it is missing where you work, ask the owner where the image is (no other copy is recorded).
4. **START**, accept the data-loss warning, wait for READY.
5. ⚠ **Click Cancel on every Windows "format the disk?" prompt** afterwards. The BOOT, rootfs and placeholder partitions are unreadable to Windows by design, Windows will offer to format them, and formatting destroys the flash. This is why a card that was flashed must not be "tidied" in Explorer.
6. Layout after the flash: BOOT (FAT32, about 112 MB), rootfs (ext4, about 6.7 GB) and EASYROMS (an NTFS placeholder of about 752 MB, converted and grown on first boot). Windows shows BOOT (115 MB) and the placeholder EASYROMS (788 MB) as two drives; the rootfs is invisible to it (PC-proven, 1 Sep 2026 and 28 Nov 2026). Drive letters are not guaranteed: identify by label and size ([testing an SD card](testing-an-sd-card.md)).
7. ⚠ Games go on card 1 only after the flash and the first boot. The flash rewrites the whole card. The order of the whole set-up, with the steps that wait for the owner's order, is in [setting up an R36H](setting-up-an-r36h.md), section "Order of work".

The BOOT partition holds `boot.ini`, the kernel `Image`, `uInitrd`, `.dtb` files, `ScreenFiles/` (the Panel Picker folders) and splash bitmaps.

## 2. Screen driver (dtb), before the first boot

`boot.ini` pins the rootfs (the Linux system partition) by UUID. ⚠ Never copy a stock card's `boot.ini` onto a freshly flashed card: an image of another family can carry a different rootfs UUID (dArkOS does, table above), and the device fails to boot if `boot.ini` points at a UUID the card does not have (unproven: no record shows it tried). The MultiPanel image flashed on 1 Sep 2026 carried the same rootfs UUID as the stock card in its own `boot.ini` (PC-proven: read on the card in the PC reader, `areas/gaming/vintage/r36h/memory/20260901-c-arkos-multipanel-flash.md`, step 2). Let the fresh image's own `boot.ini` stand. Only the dtb (the device-tree blob that tells the kernel which panel and hardware timings to use) is swapped in.

**The same-name trap.** The dtb filename `boot.ini` loads is not the same file on every image:

| Card or image | dtb that `boot.ini` actually loads | Notes |
|---|---|---|
| Stock 64 GB card | `rk3326-rg351mp-linux.dtb` | The other two `.dtb` files on the stock card (`gameconsole-r36s.dtb`, `rg351mp-kernel.dtb`) are unused leftovers |
| MultiPanel image | `rk3326-r35s-linux.dtb` (BOOT root) | `rk3326-rg351mp-linux.dtb` exists on this image too, but `boot.ini` does not load it: the first-boot script only checks that it exists. Overwriting it changes nothing |

Both rows are PC-proven: read from console 2's stock card and from the image's BOOT partition (1 Sep 2026, again 28 Nov 2026).

Always confirm which filename `boot.ini` itself references before copying a dtb in (`grep` it; the MultiPanel image's `boot.ini` loaded `${PanelPathSlash}rk3326-r35s-linux.dtb` at line 198, the root file when no panel is chosen: PC-proven, console 2's card, 28 Nov 2026). Do not assume by filename similarity across images.

**The proven dtb is the one on that unit's own stock card**, if the unit came with one. For another unit, use that unit's. Without one, use the image's default and the Panel Picker. Step 2 writes to the BOOT partition of the card in the PC reader: the agent says the change and does it after the owner's yes.

1. Compare `Image` and `uInitrd` between the image and the stock card first (byte-identical on the one unit checked, so the stock dtb is compatible with the image's kernel and initrd: PC-proven, console 2, 1 Sep 2026 and 28 Nov 2026; the screen then worked: device-proven, console 2, same dates).
2. Copy the proven dtb over the BOOT-root `rk3326-r35s-linux.dtb`, then check its MD5. The MD5 of the unit's proven dtb is on that unit's state page, not here. Keep no copy of the image's own `rk3326-r35s-linux.dtb`: when it is needed again, it is the image's default dtb in `areas/gaming/vintage/r36h/bulk/firmware/` ([R36H backup and restore](r36h-backup-and-restore.md), "What is backed up, and the gap"), and the image itself holds it (section 1, step 3, says where the image is).
3. ⚠ The MultiPanel image's own default driver (Panel 4 lineage) has never been tested on a console in the records (unproven): the stock dtb was used because it was already proven. If the stock dtb ever needs replacing, the Panel Picker is the documented fallback, not a fresh guess at a panel number.

The stock dtb declares the panel `elida,kd35t133` with 50, 60 and 75 Hz timings. Its model string is `Game Console R35S/R36S fix by lxc`. It does not byte-match any reference panel file of the XNL "R36 Panel Version Checker", but its model string places it in the same lineage as the image's Panel 4. These facts, and the panel folders below, are PC-proven (read on the PC, 1 Sep 2026).

**Panel folders** (`BOOT/ScreenFiles`, MultiPanel image):

| Folder | PID.txt | dtb model string |
|---|---|---|
| Panel 0 | Original Panel | plain odroidgo3, elida kd35t133 |
| Panel 1 | PANEL 1 | "fix by AeolusUX" |
| Panel 2 | PANEL 3 (sic) | "fix by AeolusUX" |
| Panel 3 | PANEL 3 | "fix by AeolusUX" |
| Panel 4 | PANEL 4 | "fix by lxc" (image default in the root) |
| Panel 4 - V22 | PANEL 4 V22 | "R36S V22" |
| Panel 5 | Soy Sauce Console | its own kernel Image |

**Panel Picker.** The Panel Picker is the owner's, with the console in hand: he holds **R1 plus a button** at power-on to pick a panel: UP is 1, RIGHT 2, DOWN 3, LEFT 4, X 5, A 0 (original, Panel 0). This saves a `PanelNum` in the u-boot environment and loads the dtb from `ScreenFiles/Panel N/` instead of the BOOT root. The device powers off by itself after saving: he powers it on again normally. **R1 plus Vol-** at power-on writes a `nopanelchooser` flag and returns to the root dtb. Do not use the Panel Picker during the first boot, which takes up to 10 minutes on its own. The Panel Picker and its combinations are unproven: they are the image's documented mode, recorded on 1 Sep 2026, and no record shows them used on a console. `panel=unset` in `/proc/cmdline` confirms the `ScreenFiles/Panel N/` copies are not in use: the boot-root dtb is what is live (device-proven, console 2, 9 Sep 2026).

**Do not revive the TF2 UHS device-tree edit.** A `no-1-8-v` property on `/dwmmc@ff380000` was planned to force the TF2 slot out of UHS mode and abandoned before it was applied: the TF2 fault happens at `cmd 0x202000`, the DesignWare controller's own clock-update command timing out before `CMD0`, and `no-1-8-v` is honoured by `sdhci` hosts, not the `dw_mmc` driver this SoC uses. The live dtb was never modified. Trail: the abandoned edit.

## 3. First boot

The owner moves the cards, powers the console on and off and works its menus in this section; the agent reads the console over SSH (step 7) and relabels only on his order (step 6).

1. Card 1 goes in **TF1**; card 2 out. Power on and wait up to 10 minutes: the console reboots itself once or twice while `expandtoexfat.sh` grows EASYROMS to the card's full size, formats it exFAT (16 KB clusters), then unpacks the default folder tree and themes. On one flash EASYROMS expanded to 228.7 GB from a 752 MB placeholder (device-proven, console 2, 1 Sep 2026; again on 28 Nov 2026 on a smaller card).
2. ⚠ **The growth uses the size the card claims.** On a counterfeit card that holds less than it claims, the end of that partition is unreliable: keep such a card filled below what it has proven to hold ([testing an SD card](testing-an-sd-card.md)).
3. **Black screen after boot**: see the next section.
4. EmulationStation's theme lives in the rootfs: The owner re-picks it in the menu (Start → UI Settings → Theme Set). A freshly flashed card starts EmulationStation until the boot change ([setting up an R36H](setting-up-an-r36h.md), section "The boot change"); on a console that starts Rowstack, EmulationStation's menus are reached only through the rescue menu's option 1 ([R36H hardware and software](r36h-hardware-and-software.md)).
5. A card 2 left in TF2 by mistake is harmless: `expandtoexfat.sh` only touches `/dev/mmcblk0p3`, and without the Dual SD Manager card 2 is seen (`mmc1 … SDR104`) but not mounted (device-proven, console 2, 28 Nov 2026).
6. ⚠ **Relabel the games partition before `game-library` touches it** (the owner, or the agent on his order: File Explorer → Rename; [card safety](card-safety.md)). Two attached or configured cards labelled `EASYROMS` would make `core/discards.root_names_for_label` return both roots, so one card's rulings would apply to the other. Shut the console down (Start → Quit → Shutdown) before taking the card out. ArkOS mounts the games partition by device, not by label: `fstab.exfat` has `/dev/mmcblk0p3 /roms exfat ...`, and `expandtoexfat.sh` sets the label only at format time. Device-proven (console 2, 28 Nov 2026): the card relabelled after its first boot still mounted on `/roms`. Device-proven (console 3 and console 1, 1 Dec 2026): a stock card 1 relabelled on the PC was read in its console under its new label on `mmcblk0p3`.
7. Read back over SSH: the BOOT partition about 112 MB, the root about 9.9 GB ext4, and EASYROMS exFAT on `/roms` at the card's claimed size ([reaching an R36H](reaching-an-r36h.md)). Device-proven (console 2, 28 Nov 2026).

## Black-screen recovery

The steps of this section are the owner's, with the console in hand. If the screen stays black on boot: he powers off, then powers on holding **R1 + LEFT** (Panel 4, the image's default) or **R1 + A** (Panel 0). The console saves the choice and turns off by itself; he powers it on again normally. **R1 + Vol-** returns to the stock root dtb. Other panels: R1 + UP is 1, RIGHT 2, DOWN 3, X 5. One combination at one power-on is the whole step; there is no second combination after it. These are the Panel Picker's combinations (section 2), unproven on a console. When the screen is still black after both R1 + LEFT and R1 + A, the agent tells the owner what was tried and stops: no record gives a further step.

Never leave section 2 out of the flash steps. When the unit has no stock card, section 2 says what to do.

## The boot splash: worked on one card, crashed on another

Before each step of this section that writes to the console, the agent says the change (the file or the setting, the old value and the new one) and waits for the owner's yes; a step marked as the owner's is done by his hands.

This section is a record, not a recipe. The two records of the splash disagree, and both stand with their dates:

- **Device-proven (console 2, 15 Sep 2026)**, on the card flashed with the MultiPanel image on 1 Sep 2026: the unicorn theme (made the boot theme with the Plymouth Theme Changer on 10 Sep 2026), then the pixel-art theme, drew at boot and stayed up until Rowstack's `app.py` closed it, with the three quit units masked.
- **Device-proven failure (console 2, 28 Nov 2026)**, on a card freshly flashed with the same image: the pixel-art theme installed by hand, plymouthd crashed at every start, no picture was drawn, and it was undone the same evening.

**What differs between the two cards, and the cause of the crash, were not found. Whether the splash works on a freshly flashed card is unproven.** The other boot oddities are in [setting up an R36H](setting-up-an-r36h.md) (the boot change), and the reserve and the rescue menu are in [R36H hardware and software](r36h-hardware-and-software.md).

What was learned before applying it, read from the freshly flashed card (device-proven, console 2, 28 Nov 2026, over SSH, unless a line says it is inferred):

- The splash is Plymouth. On the image used, plymouthd starts from the root partition, not the initramfs: `plymouth-start.service` at about 3.75 s, after the root mount at about 2.26 s. `uInitrd` holds no Plymouth file, so nothing on the BOOT partition needs rebuilding, and `boot.ini` loads `uInitrd` by fixed name.
- The kernel command line carries `quiet splash plymouth.ignore-serial-consoles`. The `script` plugin and both renderers are installed. The root partition had about 3.1 GB free; BOOT had 68 MB.
- With no `/etc/plymouth/plymouthd.conf` and no `default.plymouth`, plymouthd falls through to `themes/text.plymouth`. This is inferred from Plymouth 0.9.4's source order, not read on the device. BaRT (the rescue menu) reads its title from `grep ArkOS` in `themes/text.plymouth`, so whatever replaces that file must keep the `title=ArkOS…` line.
- `plymouth.service` is an alias of `plymouth-quit.service`. Masking a unit does not mask its aliases: masking only `plymouth-quit` let the alias quit the splash early (device-proven, console 2, 15 Sep 2026, on the earlier card). All three units (`plymouth-quit`, `plymouth` and `plymouth-quit-wait`) must be masked together.
- The stock "Plymouth Theme Changer" backs up `text.plymouth`, removes the previously applied theme folder, copies the new theme in and overwrites `text.plymouth`. Its Revert copies `text.plymouth.orig` back and leaves the theme folder. ⚠ Its Preview kills and starts plymouthd by hand for 5 s and proves nothing about the boot. A splash started by hand dies in 1 to 2 s (device-proven, console 2, 15 Sep 2026), so only a real boot tests it, and that needs the owner at the screen.

What was done on console 2 on 28 Nov 2026, with the owner at the screen, and undone: stage the theme files in `/tmp`, install the theme folder, make it the boot theme by copying its `.plymouth` over `text.plymouth` (backup first, `text.plymouth.orig`, keep the `title=` line), and keep the splash up with the masks (`boot_splash.py --apply`, in `workbench/rowstack/device-scripts/`). The theme's files were `unicorn.plymouth`, `unicorn.script` and 24 progress pictures of 640x480 (`progress-0.png` to `progress-23.png`), kept in `areas/gaming/vintage/r36h/bulk/tools-tree-20261128/plymouthThemes/` (the pictures and script were generated by a Rowstack art run, now at `archives/gaming-records/rowstack-build/`). Result at the owner's boot: the logo, a long black screen, a loading screen, Rowstack, black again, the loading screen again. `dmesg` showed `plymouth-start.service: Main process exited, code=killed, status=11/SEGV` at 3.82 s and again at 4.47 s, so no picture was ever drawn, although the theme files were correct. The plymouth on that image is from 2019 and ships `script.so`, `text.so` and `details.so` only; the original theme's module `ubuntu-text` is not even installed, so the stock splash was most likely never drawn there either. The "black again, loading screen again" was a separate fault, the double start of Rowstack ([setting up an R36H](setting-up-an-r36h.md)).

The undo: unmask the three units, restore `text.plymouth` from `text.plymouth.orig`, delete `appliedTheme` and the `unicorn/` folder the install put in `/usr/share/plymouth/themes/` (the theme's files stay on the PC, where the paragraph above says), then the owner reboots. Undoing only the masks leaves the picture on screen until about 11 s, then black until Rowstack draws (device-proven, console 2, 15 Sep 2026).

To retry: run `plymouthd --debug --debug-file=/tmp/ply.log` on a real boot (kernel command line `plymouth.debug`) to find what segfaults, then redo the install.

Hazards if it is ever tried again (1 and 2 device-proven, console 2, 15 Sep 2026; 3 and 4 unproven):

1. ⚠⚠ With the quit units masked, only Rowstack, the rescue menu and the rescue EmulationStation close the splash. If Rowstack dies before its own `plymouth quit`, the screen holds the picture until three fast crashes open the rescue menu. If the rescue menu were not visible, the console could not be repaired from Windows, because the Linux partition is ext4. Prove the rescue menu first, with B held at power-on for about 20 to 30 s.
2. ⚠ The rescue menu's text is drawn but invisible if tty1 stays in graphics mode after the splash ends; the `KD_TEXT` ioctl `0x4B3A` restores it, and the rescue script does this.
3. ⚠ An ArkOS update restores the stock start-up script but not the masks. What the stock script does with a held splash is unproven. If the recipient might update ArkOS, ship without the masks.
4. ⚠ Do not run `update-initramfs` or upgrade the `plymouth` package: both would write a new `initrd.img-*` onto the BOOT partition, which had 68 MB free. This is inferred, not tested.
5. The theme changer can undo the install silently: choosing another theme removes the applied theme's folder, pictures included.
6. Do not add the splash to the same reboot as the first Rowstack boot: if the screen stays black, nobody could tell which change caused it.
