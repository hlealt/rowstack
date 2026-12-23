# Card safety

> Copy of the device expert's page, written by `docs/make_r36h_guide.py`; do not edit it here. Paths that start `areas/`, `.rbtv/` or `archives/`, and the `game-library` tool, are in the owner's installation, not in this repository.

An agent reads disks freely (`Get-Disk`, `Get-Partition`, `Get-Volume` and other commands that change nothing). Every other disk command, formatting and flashing a card included (`format`, a disk or volume cmdlet that changes something, `diskpart`, `dd`, a flasher), an agent runs only on the owner's order for it. His order is his request, in the conversation at hand, that names the action and the card; a request to set up a device or fill a card is not an order to format or flash, and an order for one card or one action covers no other. Without his order the step is written for him as below. On his order: identify the target first with the read commands, by label and size and, when two cards must be told apart, by volume serial; run the command only on the disk that matches the card he named; when the target cannot be told from another disk, stop and ask him. `-WhatIf` does not make a format safe, because every Storage cmdlet ignores it. When one of the warnings of this page covers an ordered command (a format after a flash, a format of a fenced card), tell him what it destroys before running it. An agent never writes to a card or a console from a shell; the only agent writes to a card are the write verbs of `game-library`, run in preview first, at the owner's request, with the card in the PC reader (running-game-library, [filling-a-card](filling-a-card.md)). There are two exceptions. The RP6: reaching the RP6, section 6, says what an agent may write there by `adb`, and under which conditions. The R36H: after the owner's yes to each change, an agent writes on the console over SSH, and copies onto its card in the PC reader the files `game-library` has no verb for, in the steps the R36H pages give ([reaching an R36H](reaching-an-r36h.md), section 5, for the console). A card inside the RP6 is identified by its id under `/storage`, read as setting up the RP6, section 3, says. Putting a card into a device, and swapping cards, are also his steps: the agent prepares, checks and guides.

Result of this page: before any work that touches a card, the card is identified, the hazards below are checked, and every step that is the owner's, a format or flash without his order included, is handed to him as an exact instruction instead of being done.

Inputs: the card's label and size as the owner gives them or as the PC shows them. When either is missing, ask for it; do not infer the card from a drive letter. For a card inside the RP6 the input is its id under `/storage`, read as the first paragraph says.

## Identify the card

Identify a card by its label and its size, never by a drive letter. Letters move between sessions, and two cards can carry the same label.

- The name a reader shows for a card is the reader's own (a USB adapter's name), not the card's; the card's model is invisible to software.
- Drive letters follow the reader slot, not the card. Identify a card by its label, then by its volume serial when two cards must be told apart (a format changes the serial). A card's own identity (name, maker) is readable only in the console, and it can lie about size and still be genuine: only a full write-and-read test settles a card ([testing-an-sd-card](testing-an-sd-card.md)). The reader can also halve the measured speed, and two cards in one dual reader share its bandwidth.
- Check the drive directly when the tool does not list it: the tool's volume list leaves out a card that has no label, and an agent that trusted the list told the owner the card was not plugged in.
- Give a card a plain ASCII label. A label with an accented letter crashed every `game-library` verb while the card was attached (`UnicodeDecodeError` in the tool's volume listing).
- Each card root in the registry carries the card's volume label, so a ruling about a card survives a drive letter moving. The names, sizes, labels and holders of the owner's cards are in cards.md.

## Hazards, each with what to do

**Never format after a flash.** Windows offers "format the disk?" after a card has been flashed; formatting destroys the flash. Cancel every such prompt.

**A flash rewrites the whole card.** Put games on the main card only after the flash and the first boot.

**A cloned card does not come online while its twin is attached.** Two cards with the same disk signature make Windows park the second one offline with no drive letters, so it looks dead. Bringing it online rewrites the signature, and every disk operation needs an elevated shell: The owner, or the agent on his order ([card safety above](#card-safety)), does it, one card at a time (card 2 note).

**A counterfeit or undersized card corrupts the last files written, not random ones.** Never trust a size or a file-count match on a suspect card; checksum-verify a bulk copy. A flaky reader can look the same (`MediaLoaded = False` while a size is still reported): swap the reader before condemning the card. A card that reports less than its sold size is suspect until a test says otherwise; [testing-an-sd-card](testing-an-sd-card.md) says how to test it.

**A passing `verify` is not proof of a sound card.** `verify` compares names, rows and placement, not content. On a suspect card, byte-compare after every copy (a sha256 comparison of the card against the library); on a faulty card `verify` passed while some zips were corrupt.

**Never format a card that carries a bad-block fence.** A fence folder holds files over the bad areas of a faulty card; a format frees those clusters. Delete only the non-fence test files and never the fence folder ([testing-an-sd-card](testing-an-sd-card.md)). When a new bad area appears after the card is filled, move the corrupt files into the fence folder (a same-volume move keeps their clusters allocated, so the area is fenced too), copy those games again with `game-library copy ... --apply` (it rewrites only what differs) and byte-compare again; byte-compare before handing the card over and after any later copy. Do not capacity-test a card the owner rules out.

**An agent cannot delete on a card root.** The harness blocks `Remove-Item`, `rm` and `game-library delete --apply` against a card. Hand the owner the exact command prefixed with `!`; do not reshape it to get round the block. Move files instead of deleting when a move is enough.

**Never copy the library's menu file over a card's, and never compare a card's menu file against the library's; game files only.** Menu files (`gamelist.xml` and its `.bak-*` history) hold fields only the card has, such as favourites and play counts. A "size check" that copied the library's `gamelist.xml` over a card's menus wiped them, and the older backups were overwritten in the same mistake (trail). Compare game files only.

**The R36H's "Switch to SD2 for ROMs" menu item is not free.** It copies the whole `ports` folder and some ArkOS scaffolding onto the target card, so budget for that before promising a second card will hold a library. Do not toggle it to tidy anything: doing that once blanked all menu artwork, and the fix was a cold power-off, not a file change. PICO-8 and ScummVM entries that appear on a freshly switched card are ArkOS's own stock content (under 1 MB), not a duplication.

**Card names and slot names are different things.** The R36H's menu uses "SD2" for its second card slot, which is not the card a document may also call SD2. Read "SD2" in a document by its context, and name a card by its label.

**A Linux partition cannot be written from Windows.** The card's `ext4` partition is read-only from the PC; [reading-a-linux-card-on-windows](reading-a-linux-card-on-windows.md) says how to read it.

## Hand over an owner step

When a step is his (a format or flash without his order, insert, eject, a deletion the harness blocks), write it as one exact instruction with the card named by label and size, say what it does and what it destroys, and wait for his word that it is done. State what the step changes; do not run it to see. Preserve saves, configuration and the original firmware, and stop after an unexpected destructive plan or a wrong target, and resolve it before going on.
