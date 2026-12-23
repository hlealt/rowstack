# Reaching an R36H

> Copy of the device expert's page, written by `docs/make_r36h_guide.py`; do not edit it here. Paths that start `areas/`, `.rbtv/` or `archives/`, and the `game-library` tool, are in the owner's installation, not in this repository.

This page gets a shell on a running R36H over SSH, from the PC or from another network through Tailscale, and says what can safely be done there. The inputs are the console's address and the computer you work from. The address is not on this page: it is in the machines page, with the console's Tailscale name, and a recorded address is history: it may have changed since it was written (section 6). When the machines page has no usable address, ask the owner to read it on the console (section 1), or scan the subnet (section 6); do not reuse an address from an old note. More than one R36H exists, so check which console answered before you change anything (section 4, "Which console is this").

Before connecting, read reaching a machine: it holds the route from the server to the owner's machines. This page holds the part that is specific to the R36H.

Work over SSH before moving a card to the PC. It is faster, and it is the ground truth: the console's own view (`mount`) is visible only from the console. Use it when the card verifies clean on the PC but the console disagrees, when a file lives on the Linux partition (`/opt/system`, `~/.emulationstation`), when a change must be tested without unplugging the card, when a Tools-menu install or a Rowstack deploy is needed, and for any question about what the console reads.

The proof words are defined in the section "Proof words" of device expert; a fact on this page that carries none is unproven. A copy that landed, a hash match and a run on the console are different proofs; say which one you have. This page does not hold the card steps; read [card safety](card-safety.md) before anything touches a card.

## 1. Connect on the same Wi-Fi

| Who | Step |
|---|---|
| Owner, on the console | On a console that starts Rowstack: Row Stack → System → Network → **Remote access (SSH)**, or option 3 of the rescue menu. On a console that still starts EmulationStation (a fresh image before the boot change): Tools → Network → **Enable Remote Services.sh**. It does not persist: repeat it after every reboot, a reboot you trigger over SSH included. "Connection refused" after a reboot is this, not a failure. |
| Owner | The console is on the home Wi-Fi. The address is shown by Row Stack → System → Network → **Network details** (Rowstack) or Tools → Network → Network Info (EmulationStation). |
| PC | Join the same Wi-Fi: `netsh wlan connect name=<the home Wi-Fi's profile name>` (a saved profile). A PC on a wired network of another subnet has no route to the console: without this step every port times out and the console looks off. |
| PC | `python -c "import socket;s=socket.socket();s.settimeout(5);print(s.connect_ex(('<address>',22)))"`: `0` means SSH is up. |

Device-proven (console 2, 16 Sep and 28 Nov 2026; console 1, 30 Nov 2026): the `ark` login with `sudo`, remote access off after every reboot, and no route from the PC's wired network until the PC joined the console's Wi-Fi. The Rowstack row names are those of Rowstack's `settings.py`. The owner has turned remote access on from Rowstack (device-proven, console 2, 14 Sep 2026); the record calls the switch "Remote Services" and does not name its row or its menu path. That **Network details** shows the address is Rowstack's code (`settings.py`), unproven on a console.

Login: user `ark`, `sudo` without a password. The password is ArkOS's stock one: `areas/gaming/vintage/r36h/scripts/console.py` holds the default and reads `CONSOLE_PASS` when it is set. Write no password into any page. Interactive: `ssh ark@<address>`.

**From the server, through the Pi 3.** The Raspberry Pi 3 sits on the home network, and its row on the machines page holds its address, account and key. When the console is on the home Wi-Fi with remote access on and Tailscale is not on at the console, the server reaches it through the Pi: an SSH connection to the Pi as `henri` with the server's key, forwarded with `-W` to the console's address and port 22, then the `ark` login with its password (device-proven, console 3 and console 1, 1 Dec 2026). The full command was not recorded. `console.py` has no option for this route. A helper written for it must move files as base64, as `console.py` does (section 3): binary output read through such a helper as text corrupted a backup (1 to 2 Dec 2026).

## 2. Connect from another network: Tailscale

Plain SSH reaches the console only from the same Wi-Fi, because the console holds a private home address that nothing outside that network can dial. When the computer and the console are on different networks (the cloud server while the owner travels), use Tailscale, which puts both on one private network.

| Where the computer is | Route | On at the console | Address to use |
|---|---|---|---|
| Same Wi-Fi as the console | Plain SSH | **Remote access (SSH)** | The home address of the console |
| Any other network | Tailscale | **Remote access (SSH)** and **Tailscale** | The console's Tailscale address `100.x.y.z` |

Both switches are in Row Stack → System → Network and both are per boot: they are off again after every restart (device-proven, console 2, 16 Sep 2026: section 1 and "What is installed on the console, and its limits"). Tailscale only carries the traffic; the console's SSH program still answers.

`<name>` in the commands below is the console's name on the private network. Each console has its own: choose it before the first sign-in and write it in the console's row on the machines page, which is where an agent reads it.

### One-time setup

Before each step of this section that writes to the console, the agent says the change (the file or the setting, the old value and the new one) and waits for the owner's yes; a step marked as the owner's is done by his hands.

**On the console.** Tailscale is installed from the static arm64 tarball, never with `apt` (the device's Ubuntu is end of life and its repositories are gone). `sudo tailscale set --operator=ark` lets the user `ark` run Tailscale commands without `sudo`. What remains is sign-in with this one command:

`sudo tailscale up --hostname=<name> --operator=ark --accept-dns=false`

- `--hostname=<name>` is the console's name on the private network, `--operator=ark` keeps the user `ark` allowed to control Tailscale, and `--accept-dns=false` stops Tailscale from rewriting the console's name lookups.
- Run it in one of two ways: on the handheld, Row Stack → System → Network → **Tailscale account** → **Sign in** (it starts `tailscaled`, stops any sign-in already waiting, runs the command with `--qr` and shows the QR code with the link under it; press A once when the website says connected); or over SSH on the home Wi-Fi after `sudo systemctl start tailscaled`.
- ⚠ The handheld's **Sign in** runs `Tailscale.sh`, which sets the name itself. Since 23 Dec 2026 (the owner's word, form AC-2342) the copy in `areas/gaming/vintage/r36h/bulk/tools-tree-20261128/Network/Tailscale.sh` names each console from the label of its card 1 (a card 1 labelled `NAME-SD1` gives `r36h-name`; no readable label, or `EASYROMS`, gives `r36h`): PC-proven with stand-in commands, unproven on a console, and a console keeps the old script, which always says `r36h`, until the new copy is put on its card. To give a console the name chosen for it, sign in over SSH with the command above.
- The command prints a sign-in link and waits. Open it on another device and sign in with the owner's Tailscale account, the same account every computer uses. Devices on different accounts cannot reach each other (unproven: Tailscale's documentation, `https://tailscale.com/kb/1084/sharing`).
- ⚠ **Type every setting, every time.** On a signed-out console Tailscale refuses a `tailscale up` that leaves out a saved setting. Never shorten it to `tailscale up --hostname=<name>`. To change one setting later, use `sudo tailscale set <flag>`. (Unproven: Tailscale's source, `cmd/tailscale/cli/up.go` of v1.102.4.)
- ⚠ The sign-in link is short-lived. A `tailscale up` killed by a timeout takes the pending link with it, so fetch the link and use it in one sitting (unproven: no record found shows it on a console).
- ⚠ Console DNS stays off. The console only needs to be reached. Letting Tailscale rewrite its name lookups can leave it unable to look up internet addresses after it is powered off with Tailscale on, because the daemon is not started at boot and nothing restores the old settings. (Unproven: Tailscale's source, `net/dns/direct.go` of v1.102.4, and its issue `https://github.com/tailscale/tailscale/issues/18757`.)

The install, the operator setting and a full sign-in are device-proven (console 2, 16 Sep 2026).

**On each computer.** Install Tailscale and sign in to the same account. On a new Linux server: `curl -fsSL https://tailscale.com/install.sh | sh`, then `sudo tailscale up`, open the printed link on another device and sign in. On Windows, right-click the Tailscale tray icon (it may be in the hidden-icons area) → **Log in**. A Windows computer can be signed in yet switched off (`tailscale status` says "Tailscale is stopped."): turn it on from the tray icon or with `tailscale up`. Install `paramiko` once (`pip install paramiko`): `console.py` uses it. Do not use an auth key for one server; if one is ever used it is a password and is never committed, and it is never an ephemeral key, because an ephemeral device is removed as soon as it goes offline. No firewall port has to be opened on the server: Tailscale needs outbound UDP 41641 and 3478 plus HTTPS 443, and if UDP is blocked the link still works, relayed. (Unproven: Tailscale's documentation, `https://tailscale.com/kb/1031/install-linux`, `https://tailscale.com/kb/1022/install-windows`, `https://tailscale.com/kb/1085/auth-keys`, `https://tailscale.com/kb/1082/firewall-ports`.)

**In the Tailscale admin page.** A device's login key expires after 180 days by default, and then every connection to it stops silently. Neither the console nor the server can easily sign in again from a browser, so turn expiry off for both: admin page → **Machines** → the device's row → the **…** menu → **Disable Key Expiry**. (Unproven: Tailscale's documentation, `https://tailscale.com/kb/1028/key-expiry`.)

### Every time you connect

1. The owner, on the handheld: Row Stack → System → Network → turn on **Remote access (SSH)**.
2. The owner, on the same screen: turn on **Tailscale**. It runs a plain `tailscale up`, which Tailscale accepts only on a signed-in console, so the switch refuses on a signed-out one ("Sign in first - see Tailscale account") and when it cannot read Tailscale's state ("Could not read Tailscale - try again"). Both refusals are intended.
3. ⚠ A Wi-Fi with a sign-in web page (a captive portal) blocks Tailscale until that page is completed, and the console has no browser to complete it. Use a phone hotspot or a network with no sign-in page. The documentation states the blocking (unproven: `https://tailscale.com/docs/integrations/captive-portals`); that the console cannot complete the page is an inference from its having no browser.
4. On the computer: `tailscale ip -4 <name>` prints the `100.x.y.z` address, `tailscale ping <name>` checks the link, and then `ssh ark@100.x.y.z`.

Which address form to use: the `100.x.y.z` address works whenever the link is up and involves no name lookup, so use it in scripts. The full name (`<name>.<the private network's name>.ts.net`) needs Tailscale's name lookup (MagicDNS) on. The short name `<name>` needs MagicDNS on and the computer to have accepted Tailscale's DNS. On a Linux computer, short names stop resolving when another service rewrites `/etc/resolv.conf`. (Unproven: Tailscale's documentation, `https://tailscale.com/kb/1081/magicdns`, `https://tailscale.com/kb/1188/linux-dns`.) Whether the `100.x` address can change when the console is removed and added again is unverified: re-read it with `tailscale ip -4 <name>` if SSH suddenly fails.

### Pointing the tools at the console

Every tool takes the address from `CONSOLE_HOST` (an environment variable) or from a `--host` option. From the installation root on the Linux server:

```
export CONSOLE_HOST=$(tailscale ip -4 <name>)
python3 -X utf8 areas/gaming/vintage/r36h/scripts/console.py run "uname -a"
python3 -X utf8 .rbtv/mirror/tech/gaming/capabilities/tools/game-library/game-library.py config-pull --host "$CONSOLE_HOST"
python3 -X utf8 .rbtv/mirror/tech/gaming/capabilities/tools/game-library/game-library.py rowstack-sync --ssh --host "$CONSOLE_HOST"
python3 -X utf8 .rbtv/mirror/tech/gaming/capabilities/tools/game-library/game-library.py inventory scan sd1
```

- `inventory scan` has no `--host`: it inherits `CONSOLE_HOST` from the shell, so the `export` line is required.
- `config-pull` and `rowstack-sync` only show what they would do; add `--apply` to write.
- On Windows (PowerShell): `$env:CONSOLE_HOST = "100.x.y.z"`, then the same commands with `python` in place of `python3`.
- Where `game-library` runs, and the games it needs, are in running game-library.

### Checking the link

On the computer, `tailscale status` lists one line per device: address, name, owner, operating system, state. The console should be listed and `active`. `direct` means a straight path; `relay "xxx"` means through Tailscale's relay servers (slower); `idle` means no traffic right now; `-` means traffic has never flowed. `tailscale ping <name>` then tells the failures apart:

| Result | Meaning |
|---|---|
| pong, and SSH connects | Working |
| pong, but SSH is refused or times out | The console's **Remote access (SSH)** switch is off (inference from Tailscale's documentation, not stated in it) |
| no pong | The console's **Tailscale** switch is off, the console is asleep or powered off, or it is not online |

In the ping output `via <ip>:<port>` means direct and `via DERP(xxx)` means relayed. On the console, `tailscale status --json` reports one of four states: nothing printed with exit code 1 means `tailscaled` is stopped; `NeedsLogin` means it runs but was never signed in (or was signed out); `Stopped` means signed in and switched off; `Running` means connected. `sudo tailscale down` keeps the login and the switch's `tailscale up` reconnects it; `sudo tailscale logout` removes the login, and the next sign-in needs the full command above. (Unproven: Tailscale's documentation, `https://tailscale.com/kb/1080/cli` and `https://tailscale.com/docs/reference/connection-types`.)

The route has been proven from a cloud server: `tailscale ping`, `console.py` over `CONSOLE_HOST` and a `config-pull` dry run all worked, through the relay, which was slow (about 220 ms from the server) (device-proven, console 2, 16 Sep 2026). Which console holds which Tailscale name, and when it was last seen, is on the machines page; whether a console is signed in now is read with `tailscale status` as above.

### What is installed on the console, and its limits

Before each step of this section that writes to the console (re-applying the service override, the fallback `--netfilter-mode=off`), the agent says the change (the file or the setting, the old value and the new one) and waits for the owner's yes; a step marked as the owner's is done by his hands.

- `/usr/local/bin/tailscale` and `/usr/sbin/tailscaled` (about 71 MB together), version 1.102.4; the service is `/etc/systemd/system/tailscaled.service`; login and settings are in `/var/lib/tailscale/tailscaled.state` and survive a reboot. Tailscale is not enabled at boot: the login persists, the connection does not. While connected it holds about 33 MB of memory. (Device-proven, console 2, 16 Sep 2026.)
- ⚠⚠ **The stock service needs `HOME`.** The override `/etc/systemd/system/tailscaled.service.d/home.conf` (`[Service]` and `Environment=HOME=/root`) lives only on the console: re-apply it after a fresh card image, then `sudo systemctl daemon-reload`. Without it the daemon never gets a sign-in link, `tailscale up` prints nothing and the screen times out (device-proven failure, console 2, 16 Sep 2026).
- ⚠⚠ **`tailscale up` on a signed-out console never just connects.** With every saved setting typed it prints a link and waits for a browser the screen does not have; with a setting left out it refuses. Anything automatic must check the sign-in state first, and refuse on an unreadable state too.
- ⚠⚠ **One sign-in at a time.** A second `tailscale up` drops the first: a link the owner already approved is lost while the website says connected and the console says logged out (device-proven failure, console 2, 16 Sep 2026). Never start one over SSH while the owner may be using the screen. Read a link from the `tailscale up` you started, never from `tailscale status --json`, which can still hold an abandoned sign-in's link.
- `pkill -f 'tailscale up'` kills its own shell when that command line also contains the words `tailscale up`. Use `pkill -f '[t]ailscale up'`, in a command of its own.
- ⚠ Tailscale is also installed on Windows computers, where `nmcli` and `systemctl` do not exist but `tailscale` does: a read without the `/opt/system` guard reports the computer's connection as the handheld's.
- ⚠ Large uploads do not get better over Tailscale: the limits of section 3 hold on every route.
- ⚠ Things that block the link on the Tailscale side: a different account; access rules edited in the admin page (once any rule is written, anything not allowed is denied); device approval, if ever switched on; `--shields-up` on the console. (Unproven: Tailscale's documentation, `https://tailscale.com/kb/1018/acls`, `https://tailscale.com/kb/1099/device-approval`, `https://tailscale.com/kb/1080/cli`.)
- The console keeps no system log, so `journalctl` shows nothing (device-proven, console 2, by 16 Sep 2026). If `tailscaled` fails to start, run it in the foreground over SSH to read its error: `sudo /usr/sbin/tailscaled --state=/var/lib/tailscale/tailscaled.state --socket=/run/tailscale/tailscaled.sock`. A known fallback for a firewall-rules failure is `sudo tailscale set --netfilter-mode=off` (Tailscale's documentation, `https://tailscale.com/docs/reference/netfilter-modes`). Both are unproven on a console.
- Tailscale's own SSH feature (`--ssh`) is not used: this is ordinary SSH to port 22 over the private network.

## 3. Run commands: `console.py`

`areas/gaming/vintage/r36h/scripts/console.py` needs `pip install paramiko`:

```
python -X utf8 areas/gaming/vintage/r36h/scripts/console.py run "mount | grep roms" "cat /proc/mounts | grep mmcblk"
python -X utf8 areas/gaming/vintage/r36h/scripts/console.py put  LOCAL  /remote/path
python -X utf8 areas/gaming/vintage/r36h/scripts/console.py put-many @pairs.txt           # many files, one connection
python -X utf8 areas/gaming/vintage/r36h/scripts/console.py get  /remote/file  %TEMP%\h1.json
python -X utf8 areas/gaming/vintage/r36h/scripts/console.py py   my_script.py arg1        # uploads to /tmp and runs it with python3
python -X utf8 areas/gaming/vintage/r36h/scripts/console.py selftest                      # proves put and get against the device
python -X utf8 areas/gaming/vintage/r36h/scripts/console.py selftest --offline            # quoting and chunking only; the console can be off
```

- ⚠⚠ **More than one file means `put-many`, never a shell loop over `put`.** `put` connects once per call and the console refuses rapid repeated connections: a 54-file deploy failed on 53 files, while each uploaded fine on its own seconds later (device-proven failure, console 2, 16 Sep 2026). The failures look like bad files or bad paths and are neither. `put-many` takes a manifest of `LOCAL<TAB>REMOTE` lines and moves them all over one connection, each sha256-verified.
- ⚠ **One simple command per `run` argument.** A `;` inside an argument, or quotes that hold a `|` or a space inside the command, break the argument: a `grep` waited for input (device-proven failure, console 1, 30 Nov 2026). Give each command its own argument, without `;`, and use `grep -e <a> -e <b>` in place of a `|` in a regex. The reads of section 4 are written for an interactive `ssh ark@<address>` session.
- ⚠⚠ **From Git Bash on Windows, prefix every console command with `MSYS_NO_PATHCONV=1`.** Otherwise MSYS rewrites a device path such as `/roms/...` into `C:/Users/.../Git/roms/...` before the process starts, and the upload writes somewhere that does not exist. The tell is a `C:\` path in an error about a remote file. PowerShell is unaffected.
- ⚠ **This device's SFTP is broken**: ENOENT on every path, on a build whose plain command channel is healthy. Do not use `sftp`, `scp` or `paramiko.sftp` directly: `sftp put` returned ENOENT on every open-for-write, even for a 6-byte file, and `sftp.get` raises `FileNotFoundError` on a file that `cat` reads fine (device-proven failure, console 2, 9 and 12 Sep 2026). `put`, `get` and `py` move bytes as base64 over the ordinary command channel, in chunks of 20,000 base64 characters, each chunk one command, and every transfer is sha256-verified on both ends, so a truncated file aborts loudly. Do not try to fix the device's SFTP server: it is stock ArkOS and out of scope.
- ⚠ **Large uploads over SSH fail**: streaming into `cat` was reset by the console after about 1 MB, and a 3 MB burst dropped it off the network until a button reboot (device-proven failure, console 2, 9 Sep 2026). That is why the chunk is pinned at 20,000 base64 characters (the size proven on the console on 9 Sep 2026: `CHUNK` in `console.py`; do not raise it) and `put` refuses a file over 2 MB. Scripts, configs and JSON reports are fine; anything bigger the console downloads itself, or it goes on the card in the PC reader.
- `py` runs python 3.7 with the standard library only and no PIL (unproven: no record found shows the missing PIL read on a console); the exact version and its proof are on [R36H hardware and software](r36h-hardware-and-software.md). Use it to hash files, rebuild lists and edit XML on the device, then fetch results with `get`. The disk is slow: budget minutes for a full library walk (unproven: no record found times a walk on a console).
- ⚠ Bash heredocs on Windows mangle backslashes, and a Python string with `'\\'` inside `bash <<'EOF'` failed to parse. Write device scripts to a file and send them with `console.py py`, or use `chr(92)` for a backslash.
- ⚠ Piping a long loop into `head` closes the pipe and kills the loop (it stopped after 5 consoles). Write the output to a file, then read the file.

## 4. Read the console's view first

### Which console is this

Neither the host name nor the address tells two R36H consoles apart: two consoles answered with the same host name, `rg351mp`, at the same address, at different times of the same day (device-proven, console 1 and console 3, 1 Dec 2026). What tells two consoles apart is the labels of the cards read on `mmcblk0p3` and `mmcblk1p1`, the MAC address, the machine id and the cards' identity (`cid`). Before the first change of a session, read the console's identity and compare it with the console's part of the R36H state page and its row on the machines page. These reads change nothing:

```
hostname; uname -a; cat /etc/os-release; python3 --version; cat /etc/machine-id      # machine
ip -br addr; cat /sys/class/net/wlan0/address 2>/dev/null; cat /sys/class/net/eth0/address 2>/dev/null      # address and MAC
lsblk -b -o NAME,SIZE,FSTYPE,LABEL,UUID,MOUNTPOINT      # cards: labels and sizes in bytes
for d in /sys/block/mmcblk*; do echo $d; cat $d/device/cid $d/device/name $d/device/manfid $d/device/oemid 2>/dev/null; done      # card identity
```

The mounts are the first two reads of the next list. A card's identity (`cid`, `name`, `manfid`, `oemid`) is readable only here, never through a USB reader, and a stock card's volume serial does not identify it. These reads and the two mount reads are unproven as written until they are run on a console. When the identity differs from the records, stop and tell the owner: it differs when a value read on the console is not the one the state page gives for the console you meant to reach. When the state page gives no identity value for that console, compare the card labels read with the console's cards on the state page: they tell which console answered. Then report to the owner the values read and that the records held none to compare, and write them into the console's part of the state page as keeping the device records says.

### The console's view

Before reasoning about any file, run:

```
mount | grep -E "roms|opt/system"     # is /roms a plain card, or a mergerfs union of two cards?
cat /proc/mounts | grep mmcblk         # which partition is mounted where (card 1 = mmcblk0p3, card 2 = mmcblk1p1)
md5sum /roms/<system>/gamelist.xml /mnt/sd1_internal/<system>/gamelist.xml   # two cards joined only: the same bytes the PC wrote?
ls -la "/roms/<system>/<file>"         # can Linux stat the file at all (case, encoding)?
```

**Which path is card 1.** With two cards joined by the Dual SD Manager, `/roms` is a mergerfs union, card 1's games partition `mmcblk0p3` is `/mnt/sd1_internal` and card 2's `mmcblk1p1` is `/mnt/sd2_external` (device-proven, console 2, 28 Nov 2026; console 1 and console 3, 1 Dec 2026). Write a card file under `/mnt/sd1_internal` or `/mnt/sd2_external`, never under `/roms`, so you know which card took the change. With one card, or with no Dual SD Manager installed, `/mnt/sd1_internal` does not exist and `/roms` is `mmcblk0p3` itself (device-proven, console 1, 30 Nov 2026): write under `/roms`. A card in TF2 with no Dual SD Manager is seen but not mounted (device-proven, console 2, 28 Nov 2026).

If `/roms` is a union (see [R36H hardware and software](r36h-hardware-and-software.md)), a path that exists on both cards resolves to the first branch (device-proven, console 2, 9 Sep 2026). Check `ps -eo args | grep "mergerfs -o"` for the branch order. Nothing on the PC can show this.

Other reads: `dmesg | grep -iE 'mmc1|mmcblk1'` (did card 2 register). ArkOS has no `lsusb`: read `/sys/bus/usb/devices/*/idVendor` and `idProduct`, and the driver with `readlink /sys/class/net/wlan0/device/driver` (device-proven, console 2, 28 Nov 2026).

For a report of how the console is, read also: the union, its branch order and its reserve (the check of the Dual SD Manager in [setting up an R36H](setting-up-an-r36h.md)), whether Rowstack runs (the stability check of the handover in the same page), the versions and the cores (`versions.txt` of a `config-pull`, [R36H backup and restore](r36h-backup-and-restore.md)), and the speed settings ([R36H performance](r36h-performance.md)).

## 5. What you can do from here

Before each step of this section that writes to the console, the agent says the change (the file or the setting, the old value and the new one) and waits for the owner's yes; a step marked as the owner's is done by his hands.

| Need | How |
|---|---|
| Edit a gamelist or any card file | Edit under card 1's or card 2's own path ("Which path is card 1", section 4). Before the edit, take the copy of "The copy before a write", below. The gamelists keep apostrophes and quotes literal; only `& < >` are escaped. Verify with `python3 -c "import xml.etree.ElementTree as E;E.parse('...')"`. |
| Install the Tools menu descriptions | EmulationStation must be down during the copy: the command and its proof are in [R36H tools menu](r36h-tools-menu.md), section "Menu descriptions". |
| Deploy a script | `console.py put` the file, then `rm -rf` its `__pycache__` and run its self-test on the device. Finish every deploy by md5-comparing both ends (line-ending normalised; a raw byte compare always lies on Windows). |
| Restart or reboot | `sudo systemctl restart emulationstation` restarts the front-end only (Rowstack, on a console that starts it), and remote access stays on (device-proven, console 1, 30 Nov 2026). `sudo reboot` restarts the device and SSH comes back off: The owner re-enables it (section 1). Trigger a reboot detached, `(sleep 2; sudo reboot) >/dev/null 2>&1 &`, or the SSH session hangs. |
| Read or edit the Linux partition | `~/.emulationstation/es_settings.cfg` (theme, `LogLevel`, `SaveGamelistsMode`), `/etc/emulationstation/es_systems.cfg`, `/opt/system/`, `/usr/local/bin/arkos_sd_daemon.sh`. EmulationStation writes no log file as the build stands ([R36H hardware and software](r36h-hardware-and-software.md)); to get one, set `LogLevel` to `debug` in `es_settings.cfg`, restart, and read `~/.emulationstation/es_log.txt`. |
| Console clock | The console has no real-time clock, and its clock can be hours off; the readings are on [R36H hardware and software](r36h-hardware-and-software.md). Never order events by file time across the PC and the console. |

Unproven, because no record found names the console and the date they were seen: the gamelists' escaping ("Edit a gamelist"), the hang of a reboot that is not detached, and the `debug` log of "Read or edit the Linux partition".

Start any deploy from a read-only state, and copy each file a write replaces before the write, as the next paragraph says. The dry run before a write, and what a request to install authorizes, are in the section "Rules that hold on every page" of device expert. For the Rowstack front-end see [Rowstack](../../README.md).

**The copy before a write.** Before the agent edits or replaces a file on the console, it copies the file to the PC with `console.py get` (section 3), never beside the file on a card's games partition (`/roms`, `/mnt/sd1_internal`, `/mnt/sd2_external`): the reason is the free-space reserve, in [R36H hardware and software](r36h-hardware-and-software.md). That copy, and each file built from it, is a working file in the sense of the rule "Keep no safety copy of a file you replace, move or delete" of device expert, section "Rules that hold on every page": delete it at the end of the job, once the job's result is checked and recorded. A backup that a page gives as a named step stays where that step puts it, as the same rule allows, and the page that gives the step names the file it leaves. The examples: `/opt/system/gamelist.xml.bak-<tag>` in the install of the Tools menu descriptions ([R36H tools menu](r36h-tools-menu.md)); the backups that `fix_batt.py` and `fix_bart.py` make of the files they patch in the boot change ([setting up an R36H](setting-up-an-r36h.md); `fix_batt.py`'s is `/usr/local/bin/batt_life_verbal_warning.py.bak-spinfix-20260915`, [R36H performance](r36h-performance.md)); and `text.plymouth.orig` of the boot splash install ([R36H boot and screen](r36h-boot-and-screen.md)).

## 6. The address changes

The console's address is not fixed. It changed when a Wi-Fi dongle was swapped for another of the same model, and SSH then timed out on the old address (device-proven, console 2, 28 Nov 2026). Owner ruling of 28 Nov 2026: the address is not fixed (no router reservation). Scan the subnet or set `CONSOLE_HOST` each session. To find the console again, scan the subnet for port 22 with a 3 s timeout, then try the `ark` login on each answer; other hosts answer port 22 too and refuse the login:

`python -c "import socket,concurrent.futures as c; f=lambda i:(lambda s:(s.settimeout(3),i if s.connect_ex(('<subnet>.%d'%i,22))==0 else None)[1])(socket.socket()); print([x for x in c.ThreadPoolExecutor(64).map(f,range(1,255)) if x])"`

Use 3 s: the same scan with 1.5 s returned nothing while the console was up (device-proven, console 2, 28 Nov 2026). The scan returns the router and the other household hosts when the PC is on the right network and the console is off, and returns nothing when the PC itself has fallen off, so it also tells the two apart. The subnet and the console's last recorded address are in the machines page. An address that answers may be another console: read its identity (section 4, "Which console is this").

## 7. Traps

- ⚠ Rowstack's Start menu has three power rows: **Restart Row Stack** restarts the front-end only and leaves remote access on; **Restart console** and **Shut down console** take the whole console down, and remote access goes with the boot (Rowstack's `settings.py`; the owner's ruling of 16 Sep 2026: "the menu power rows should be restart row stack, restart console, shut down console"). A first version of the Restart Row Stack row was seen on console 2 on 16 Sep 2026; the three rows as they are now are unproven on a console. A full reboot to Rowstack's list takes about 20 s, and Rowstack's own start inside that is about 4 s (device-proven, console 2, 15 Sep 2026): do not read 20 s as a regression. Re-check SSH before every deploy step that follows a game, and expect to ask the owner to turn remote access back on (section 1). `ssh.service` is deliberately never enabled at boot: the stock `Enable Remote Services.sh` has its `systemctl enable ssh` line commented out, and Rowstack's `settings.py` leaves it so (PC-proven: the copy of the script pulled from console 2 on 10 Sep 2026, and Rowstack's code). So nothing on this console makes it survive a boot.
- ⚠ The PC's own Wi-Fi link drops too, and it looks identical to the console being off. Check `ipconfig` for an address on the console's subnet before blaming the device; reconnect with `netsh wlan connect` and wait a few seconds. A PC on the wrong network shows as a timeout on every port.
- ⚠ A deploy script that prints its file count before connecting makes a total failure look like progress: one printed "130 files, 494.3 KB" and then failed to connect, having uploaded nothing. Read the last line, not the first, and never trust an upload log alone.
- ⚠ Anything the PC copied from the card before the session may now be behind: after editing on the device, the mirror is stale until synced card to mirror. Say so on the device's state page.
- ⚠ The default login is ArkOS's stock one: The owner changes it on the device (Row Stack → System → Network → **SSH password**, or Tools → Network → Change Password.sh on a console that starts EmulationStation), and when he does, the agent sets `CONSOLE_PASS`.
- Sub-agent claims about the device are working assumptions: read a sub-agent's report against the session record before relaying it (keeping the device records, "Working with sub-agents and with the owner").

## 8. Close

Whatever you changed on the device, close through keeping the device records: rewrite the device's state page, name the mirror-sync gap, and add a block to its recent window. The owner re-enables SSH next time; nothing you leave running survives a reboot.
