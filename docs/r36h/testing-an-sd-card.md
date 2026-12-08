# Testing an SD card

> Copy of the device expert's page, written by `docs/make_r36h_guide.py`; do not edit it here. Paths that start `areas/`, `.rbtv/` or `archives/`, and the `game-library` tool, are in the owner's installation, not in this repository.

This page gives a verdict on a new or suspect SD card: its real speed, its real capacity, whether it has bad blocks, and whether a faulty card can still be used. The card sits in a PC reader. The inputs are the card's label and size, the reader in use and the card's intended role. When one is missing, ask the owner; do not guess a drive letter.

Read [card safety](card-safety.md) first. The owner's own cards, their measured results and the fences on them are in the card registry; this page holds only the method.

## What the proof levels mean

The words are in [device expert](README.md#proof-words).

## Hazards of this work

- ⚠ An agent formats, flashes or runs another disk command only on the owner's order: [card safety](card-safety.md). It never tests a format with `-WhatIf` (every Storage cmdlet ignores it). Deleting on a card's top-level folder stays his step.
- Say before each test what it answers and what result would change the plan, and stop when the owner rules a test unneeded. The owner once asked why tests were repeated (a re-check of a faulty card, a capacity test of a card in use).
- Do not capacity-test a card the owner rules out because it is in use. Its real capacity above what it already holds stays unproven.

## 1. Identify the card and its reader

Drive letters follow the reader slot, not the card. Identify a card by label and size, then by volume serial.

1. List the attached volumes through the tool, from the `game-library` folder (`.rbtv/mirror/tech/gaming/capabilities/tools/game-library/`): `python -c "import sys;sys.path.insert(0,'.');from core import roots;[print(v) for v in roots.list_volumes()]"`. The read cmdlets are free ([card safety](card-safety.md)); this step uses the tool's list.
2. A volume with no label is left out of that list. Before saying a card is not plugged in, check the drive letter directly (`ls /f/` for `F:`).
3. Read the volume serial with `Get-CimInstance Win32_Volume | ? DriveLetter -in 'F:','T:' | ft DriveLetter,SerialNumber`. A format changes the serial.
4. To find which reader a disk is in, trace its USB parent chain with `(Get-PnpDeviceProperty -InstanceId <id> -KeyName DEVPKEY_Device_Parent).Data`. An SD-size adapter cannot be detected by software.
5. On one dual reader the first slot was the microSD port and the second the SD port, the reverse of the common order, proven by pulling a card. Never assume the order: pull the card and see which letter disappears.
6. The card's own identity (name, maker) can be read only in the console: `cat /sys/block/mmcblk1/device/name /sys/block/mmcblk1/device/manfid /sys/block/mmcblk1/device/oemid`. A card's built-in identity can look wrong (a name with no known brand) and still hold its full capacity. Only a full write-and-read test settles a card.
7. Before cards are labelled, a card still holding test data can be told apart by re-reading a block known to be bad on one of them (`reverify.py`). This is not conclusive: if the bad blocks were a reader glitch, the faulty card reads clean there too.

## 2. Speed: write and read 1 GB

This test is non-destructive. It writes a 1 GB file of random data with write-through, reads it back unbuffered and deletes it (about one minute). Set the drive letter:

```powershell
$f='T:\speedtest.tmp'; $buf=New-Object byte[] (8MB); (New-Object Random).NextBytes($buf)
$sw=[Diagnostics.Stopwatch]::StartNew(); $s=[IO.FileStream]::new($f,'Create','Write','None',8MB,[IO.FileOptions]::WriteThrough); for($i=0;$i -lt 128;$i++){$s.Write($buf,0,$buf.Length)}; $s.Flush($true); $s.Close(); $w=$sw.Elapsed.TotalSeconds
$sw.Restart(); $s=[IO.FileStream]::new($f,'Open','Read','None',8MB,[IO.FileOptions]0x20000000); while($s.Read($buf,0,$buf.Length) -gt 0){}; $s.Close(); $r=$sw.Elapsed.TotalSeconds
Remove-Item $f
"Write: {0:N1} MB/s  Read: {1:N1} MB/s" -f (1024/$w), (1024/$r)
```

`0x20000000` means no buffering. Inside the console, the same measure is `dd ... oflag=direct` and `iflag=direct` on a 1 GiB file after dropping caches.

The reader can be the bottleneck. A USB 2.0 reader capped reads at 26 to 27 MB/s, while the same card read 86.8 MB/s in a USB 3 reader. Two cards in one dual reader share its bandwidth and blur which card a reading came from. Name the reader beside every speed figure. The measured figures of the owner's cards belong in the card registry.

## 3. Real capacity: fill and verify

### First, the quick spot-check: ValiDrive

Run this before the full test: it can condemn a fake card in minutes instead of hours. ValiDrive is a free Windows program by Steve Gibson. Download it only from the author's site, `https://www.grc.com/files/validrive.exe` (its page: `https://www.grc.com/validrive.htm`); `validrive.org` is not the author's site. The owner runs it, with the card in the PC reader, and sends a screenshot of the map.

It checks 576 points spread evenly over the size the card declares: at each it reads what is there, writes test data, reads it back and puts the original back (the author's description). Reading the map:

- **Red ("No Storage") over most of it:** the card is fake. No full test is needed. The green squares show roughly how far real storage goes: each square stands for 1/576 of the declared size.
- **All green:** not a pass. It is a spot-check, so run the full test below before the card is trusted.
- **Blue or yellow (read or write error):** swap the reader before condemning the card, then run the full test.

### The full test

`captest.py <drive>\` writes 1 GiB files until the card is full. Every 1 MiB block carries a run seed and its own number. It then reads everything back and counts good and bad MiB. A fake card fails at the end (wrapped or dropped writes); a faulty card fails in the middle. At about 20 MB/s a 128 GB card takes about 2 hours. Do not run two tests in one dual reader: the timestamps of both logs coincide, although the results stay separate.

The scripts `captest.py`, `reverify.py` and `compare_card.py` are in `areas/gaming/vintage/library/scripts/card-tests/`.

After the test the card is full of test data. An agent's delete of `<drive>:\captest` is blocked by the guard on a drive's top-level folder, so the owner deletes it in File Explorer (shift+delete) before the card is used. Exception: the fence files of a faulty card (section 5) stay.

## 4. Re-check a card with bad blocks

`reverify.py <drive>\` re-reads the existing test data, read-only, and lists the bad MiB positions. The same positions bad again means faulty flash; a clean re-read means a transfer glitch. Stop when the answer is in.

A card can be faulty without being fake: bad blocks in the middle with full capacity, not failures past a real size.

## 5. Use a faulty card anyway: fence the bad areas, then byte-compare

Use a faulty card only if the owner chooses it, and only as a card 2 holding games that can all be copied again from the library. Never as a main card is the recommendation of the session that proved this method; it is not an owner rule.

1. **Fence.** Delete every test file except those covering the bad blocks, and rename their folder `_bad-blocks-do-not-delete`. The kept files occupy the bad clusters, so nothing else can be written there. The owner does the deleting.
2. ⚠ **Never format a fenced card.** A format frees the bad clusters and the next copy can land on them. Delete only the non-fence test files, then rename the drive. The owner was once about to reformat a fenced card.
3. **Fill** the card as any card 2 (see [setting up an R36H](setting-up-an-r36h.md)).
4. **Byte-compare every file with the library**: `python -X utf8 -I compare_card.py <drive>\ <system> [...]` (a sha256 per game file; ScummVM's data files need a separate compare, because the script's extension filter skips them). `game-library verify` checks names and rows, not content. It passed a card that held 15 corrupt GBA zips. On any suspect card, byte-compare as well.
5. **A new bad area can appear after the card is filled.** One card showed a second bad area (15 consecutive GBA zips, 107 MB, damage in 32 KB cluster blocks, stable on re-read) only after filling. Move the corrupt files into the fence folder (a same-volume move keeps their clusters allocated, so the area is fenced too), copy those games again with `game-library copy <system> --card <LABEL> --apply` (it rewrites only what differs), and byte-compare again. The goal is 0 mismatches.
6. Record the fence in the card's description in `.rbtv/config/gaming/inventory.json` and in the card registry. Run the byte-compare again before handing the card over and after any later copy.
