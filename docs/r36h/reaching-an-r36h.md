# Reaching an R36H

> Copy of the device expert's page, written by `docs/make_r36h_guide.py`; do not edit it here. Paths that start `areas/`, `.rbtv/` or `archives/`, and the `game-library` tool, are in the owner's installation, not in this repository.

This page gets a shell on a running R36H over SSH, from the PC or from another network through Tailscale, and says what can safely be done there. The inputs are the console's address and the computer you work from. The address is not on this page: it is in the machines page, and a recorded address is history: it may have changed since it was written (section 6). When the machines page has no usable address, ask the owner to read it from Tools → Network → Network Info, or scan the subnet (section 6); do not reuse an address from an old note.

Before connecting, read reaching a machine: it holds the route from the server to the owner's machines. This page holds the part that is specific to the R36H.

Work over SSH before moving a card to the PC. It is faster, and it is the ground truth: the console's own view (`mount`) is visible only from the console. It found in one evening a defect that three card swaps had missed. Use it when the card verifies clean on the PC but the console disagrees, when a file lives on the Linux partition (`/opt/system`, `~/.emulationstation`), when a change must be tested without unplugging the card, when a Tools-menu install or a Row Stack deploy is needed, and for any question about what the console reads.

The proof words are in [device expert](README.md#proof-words). A copy that landed, a hash match and a run on the console are different proofs; say which one you have. This page does not hold the card steps; read [card safety](card-safety.md) before anything touches a card. An agent formats or flashes only on the owner's order: [card safety](card-safety.md).

## 1. Connect on the same Wi-Fi

| Who | Step |
|---|---|
| Owner, on the console | Tools → Network → **Enable Remote Services.sh**. It does not persist: repeat it after every reboot, a reboot you trigger over SSH included. |
| Owner | The console is on the home Wi-Fi. The address is shown by Tools → Network → Network Info. |
| PC | Join the same Wi-Fi: `netsh wlan connect name=<the home Wi-Fi's profile name>` (a saved profile). A PC on a wired network of another subnet has no route to the console: without this step every port times out and the console looks off. |
| PC | `python -c "import socket;s=socket.socket();s.settimeout(5);print(s.connect_ex(('<address>',22)))"`: `0` means SSH is up. |

Login: user `ark`, `sudo` without a password. The password is ArkOS's stock one: `areas/gaming/vintage/r36h/scripts/console.py` holds the default and reads `CONSOLE_PASS` when it is set. Write no password into any page. Interactive: `ssh ark@<address>`.

## 2. Connect from another network: Tailscale

Plain SSH reaches the console only from the same Wi-Fi, because the console holds a private home address that nothing outside that network can dial. When the computer and the console are on different networks (the cloud server while the owner travels), use Tailscale, which puts both on one private network.

| Where the computer is | Route | On at the console | Address to use |
|---|---|---|---|
| Same Wi-Fi as the console | Plain SSH | **Remote access (SSH)** | The home address of the console |
| Any other network | Tailscale | **Remote access (SSH)** and **Tailscale** | The console's Tailscale address `100.x.y.z` |

Both switches are in Row Stack → System → Network and both are per boot: they are off again after every restart. Tailscale only carries the traffic; the console's SSH program still answers.

### One-time setup

**On the console.** Tailscale is installed from the static arm64 tarball, never with `apt` (the device's Ubuntu is end of life and its repositories are gone). `sudo tailscale set --operator=ark` lets the user `ark` run Tailscale commands without `sudo`. What remains is sign-in with this one command:

`sudo tailscale up --hostname=r36h --operator=ark --accept-dns=false`

- `--hostname=r36h` is the console's name on the private network, `--operator=ark` keeps the user `ark` allowed to control Tailscale, and `--accept-dns=false` stops Tailscale from rewriting the console's name lookups.
- Run it in one of two ways: on the handheld, Row Stack → System → Network → **Tailscale account** → **Sign in** (it starts `tailscaled`, stops any sign-in already waiting, runs the command with `--qr` and shows the QR code with the link under it; press A once when the website says connected); or over SSH on the home Wi-Fi after `sudo systemctl start tailscaled`.
- The command prints a sign-in link and waits. Open it on another device and sign in with the owner's Tailscale account, the same account every computer uses. Devices on different accounts cannot reach each other.
- ⚠ **Type every setting, every time.** On a signed-out console Tailscale refuses a `tailscale up` that leaves out a saved setting. Never shorten it to `tailscale up --hostname=r36h`. To change one setting later, use `sudo tailscale set <flag>`.
- ⚠ The sign-in link is short-lived. A `tailscale up` killed by a timeout takes the pending link with it, so fetch the link and use it in one sitting.
- ⚠ Console DNS stays off. The console only needs to be reached. Letting Tailscale rewrite its name lookups can leave it unable to look up internet addresses after it is powered off with Tailscale on, because the daemon is not started at boot and nothing restores the old settings.

**On each computer.** Install Tailscale and sign in to the same account. On a new Linux server: `curl -fsSL https://tailscale.com/install.sh | sh`, then `sudo tailscale up`, open the printed link on another device and sign in. On Windows, right-click the Tailscale tray icon (it may be in the hidden-icons area) → **Log in**. A Windows computer can be signed in yet switched off (`tailscale status` says "Tailscale is stopped."): turn it on from the tray icon or with `tailscale up`. Install `paramiko` once (`pip install paramiko`): `console.py` uses it. Do not use an auth key for one server; if one is ever used it is a password and is never committed, and it is never an ephemeral key, because an ephemeral device is removed as soon as it goes offline. No firewall port has to be opened on the server: Tailscale needs outbound UDP 41641 and 3478 plus HTTPS 443, and if UDP is blocked the link still works, relayed.

**In the Tailscale admin page.** A device's login key expires after 180 days by default, and then every connection to it stops silently. Neither the console nor the server can easily sign in again from a browser, so turn expiry off for both: admin page → **Machines** → the device's row → the **…** menu → **Disable Key Expiry**.

### Every time you connect

1. On the handheld: Row Stack → System → Network → turn on **Remote access (SSH)**.
2. Same screen: turn on **Tailscale**. It runs a plain `tailscale up`, which Tailscale accepts only on a signed-in console, so the switch refuses on a signed-out one ("Sign in first - see Tailscale account") and when it cannot read Tailscale's state ("Could not read Tailscale - try again"). Both refusals are intended.
3. ⚠ A Wi-Fi with a sign-in web page (a captive portal) blocks Tailscale until that page is completed, and the console has no browser to complete it. Use a phone hotspot or a network with no sign-in page. The documentation states the blocking; that the console cannot complete the page is an inference from its having no browser.
4. On the computer: `tailscale ip -4 r36h` prints the `100.x.y.z` address, `tailscale ping r36h` checks the link, and then `ssh ark@100.x.y.z`.

Which address form to use: the `100.x.y.z` address works whenever the link is up and involves no name lookup, so use it in scripts. The full name (`r36h.<the private network's name>.ts.net`) needs Tailscale's name lookup (MagicDNS) on. The short name `r36h` needs MagicDNS on and the computer to have accepted Tailscale's DNS. On a Linux computer, short names stop resolving when another service rewrites `/etc/resolv.conf`. Whether the `100.x` address can change when the console is removed and added again is unverified: re-read it with `tailscale ip -4 r36h` if SSH suddenly fails.

### Pointing the tools at the console

Every tool takes the address from `CONSOLE_HOST` (an environment variable) or from a `--host` option. From the installation root on the Linux server:

```
export CONSOLE_HOST=$(tailscale ip -4 r36h)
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

On the computer, `tailscale status` lists one line per device: address, name, owner, operating system, state. The console should be listed and `active`. `direct` means a straight path; `relay "xxx"` means through Tailscale's relay servers (slower); `idle` means no traffic right now; `-` means traffic has never flowed. `tailscale ping r36h` then tells the failures apart:

| Result | Meaning |
|---|---|
| pong, and SSH connects | Working |
| pong, but SSH is refused or times out | The console's **Remote access (SSH)** switch is off (inference from Tailscale's documentation, not stated in it) |
| no pong | The console's **Tailscale** switch is off, the console is asleep or powered off, or it is not online |

In the ping output `via <ip>:<port>` means direct and `via DERP(xxx)` means relayed. On the console, `tailscale status --json` reports one of four states: nothing printed with exit code 1 means `tailscaled` is stopped; `NeedsLogin` means it runs but was never signed in (or was signed out); `Stopped` means signed in and switched off; `Running` means connected. `sudo tailscale down` keeps the login and the switch's `tailscale up` reconnects it; `sudo tailscale logout` removes the login, and the next sign-in needs the full command above.

The route has been proven from a cloud server: `tailscale ping r36h`, `console.py` over `CONSOLE_HOST` and a `config-pull` dry run all worked, through the relay, which was slow (about 220 ms from the server). Whether this console is signed in now is on its state page, `areas/gaming/vintage/r36h/state.md`.

### What is installed on the console, and its limits

- `/usr/local/bin/tailscale` and `/usr/sbin/tailscaled` (about 71 MB together); the service is `/etc/systemd/system/tailscaled.service`; login and settings are in `/var/lib/tailscale/tailscaled.state` and survive a reboot. Tailscale is not enabled at boot: the login persists, the connection does not.
- ⚠⚠ **The stock service needs `HOME`.** The override `/etc/systemd/system/tailscaled.service.d/home.conf` (`[Service]` and `Environment=HOME=/root`) lives only on the console: re-apply it after a fresh card image, then `sudo systemctl daemon-reload`. Without it the daemon never gets a sign-in link, `tailscale up` prints nothing and the screen times out.
- ⚠⚠ **`tailscale up` on a signed-out console never just connects.** With every saved setting typed it prints a link and waits for a browser the screen does not have; with a setting left out it refuses. Anything automatic must check the sign-in state first, and refuse on an unreadable state too.
- ⚠⚠ **One sign-in at a time.** A second `tailscale up` drops the first: a link the owner already approved is lost while the website says connected and the console says logged out. Never start one over SSH while the owner may be using the screen. Read a link from the `tailscale up` you started, never from `tailscale status --json`, which can still hold an abandoned sign-in's link.
- `pkill -f 'tailscale up'` kills its own shell when that command line also contains the words `tailscale up`. Use `pkill -f '[t]ailscale up'`, in a command of its own.
- ⚠ Tailscale is also installed on Windows computers, where `nmcli` and `systemctl` do not exist but `tailscale` does: a read without the `/opt/system` guard reports the computer's connection as the handheld's.
- ⚠ Large uploads do not get better over Tailscale: the console drops off the network on SSH uploads above about 1 MB, and `console.py put` refuses files over 2 MB. Large files are downloaded by the console instead.
- ⚠ Things that block the link on the Tailscale side: a different account; access rules edited in the admin page (once any rule is written, anything not allowed is denied); device approval, if ever switched on; `--shields-up` on the console.
- The console keeps no system log, so `journalctl` shows nothing. If `tailscaled` fails to start, run it in the foreground over SSH to read its error: `sudo /usr/sbin/tailscaled --state=/var/lib/tailscale/tailscaled.state --socket=/run/tailscale/tailscaled.sock`. A known fallback for a firewall-rules failure is `sudo tailscale set --netfilter-mode=off`. Both are unverified on this console.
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

- ⚠⚠ **More than one file means `put-many`, never a shell loop over `put`.** `put` connects once per call and the console refuses rapid repeated connections: a 54-file deploy failed on 53 files, while each uploaded fine on its own seconds later. The failures look like bad files or bad paths and are neither. `put-many` takes a manifest of `LOCAL<TAB>REMOTE` lines and moves them all over one connection, each sha256-verified.
- ⚠⚠ **From Git Bash on Windows, prefix every console command with `MSYS_NO_PATHCONV=1`.** Otherwise MSYS rewrites a device path such as `/roms/...` into `C:/Users/.../Git/roms/...` before the process starts, and the upload writes somewhere that does not exist. The tell is a `C:\` path in an error about a remote file. PowerShell is unaffected.
- ⚠ **This device's SFTP is broken.** Do not use `sftp`, `scp` or `paramiko.sftp` directly: `sftp.get` raises `FileNotFoundError` on a file that `cat` reads fine. `put`, `get` and `py` move bytes as base64 over the ordinary command channel, and every transfer is sha256-verified on both ends, so a truncated file aborts loudly. Do not try to fix the device's SFTP server: it is stock ArkOS and out of scope.
- `py` runs python 3.7 with the standard library only and no PIL. Use it to hash files, rebuild lists and edit XML on the device, then fetch results with `get`. The disk is slow: budget minutes for a full library walk.
- ⚠ Bash heredocs on Windows mangle backslashes, and a Python string with `'\\'` inside `bash <<'EOF'` failed to parse. Write device scripts to a file and send them with `console.py py`, or use `chr(92)` for a backslash.
- ⚠ Piping a long loop into `head` closes the pipe and kills the loop (it stopped after 5 consoles). Write the output to a file, then read the file.

## 4. Read the console's view first

Before reasoning about any file, run:

```
mount | grep -E "roms|opt/system"     # is /roms a plain card, or a mergerfs union of two cards?
cat /proc/mounts | grep mmcblk         # which partition is mounted where (card 1 = mmcblk0p3, card 2 = mmcblk1p1)
md5sum /roms/<system>/gamelist.xml /mnt/sd1_internal/<system>/gamelist.xml   # the same bytes the PC wrote?
ls -la "/roms/<system>/<file>"         # can Linux stat the file at all (case, encoding)?
```

If `/roms` is a union (see [R36H hardware and software](r36h-hardware-and-software.md)), a path that exists on both cards resolves to the first branch. Check `ps -eo args | grep "mergerfs -o"` for the branch order. Nothing on the PC can show this.

Other reads: `dmesg | grep -iE 'mmc1|mmcblk1'`, `lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINT` (did card 2 register); `cat /sys/block/mmcblk1/device/name` and `manfid` and `oemid` (card identity, readable only here, never through a USB reader); `ip -br addr` (address). ArkOS has no `lsusb`: read `/sys/bus/usb/devices/*/idVendor` and `idProduct`, and the driver with `readlink /sys/class/net/wlan0/device/driver`. Card 1 is `mmcblk0` (`p3` is the games partition at `/mnt/sd1_internal`, merged into `/roms`); card 2 is `mmcblk1p1` at `/mnt/sd2_external`.

## 5. What you can do from here

| Need | How |
|---|---|
| Edit a gamelist or any card file | Edit under `/mnt/sd1_internal/...` (card 1) or `/mnt/sd2_external/...` (card 2), never under `/roms`, where a union hides which card you hit. Back up first (`cp x x.bak-<tag>`). The gamelists keep apostrophes and quotes literal; only `& < >` are escaped. Verify with `python3 -c "import xml.etree.ElementTree as E;E.parse('...')"`. |
| Install the Tools menu descriptions | `sudo cp /opt/system/gamelist.xml /opt/system/gamelist.xml.bak-<tag> && sudo systemctl stop emulationstation && sleep 4 && sudo cp <new gamelist> /opt/system/gamelist.xml && sudo chown ark:ark /opt/system/gamelist.xml && sudo systemctl start emulationstation`. EmulationStation reads the file only at start and overwrites it on exit, so it must be down during the copy; the screen goes black for a few seconds. See [R36H tools menu](r36h-tools-menu.md). |
| Deploy a script | `console.py put` the file, then `rm -rf` its `__pycache__` and run its self-test on the device. Finish every deploy by md5-comparing both ends (line-ending normalised; a raw byte compare always lies on Windows). |
| Restart or reboot | `sudo systemctl restart emulationstation` restarts the menu only. `sudo reboot` restarts the device and SSH comes back off: The owner re-enables it. Trigger a reboot detached, `(sleep 2; sudo reboot) >/dev/null 2>&1 &`, or the SSH session hangs. |
| Read or edit the Linux partition | `~/.emulationstation/es_settings.cfg` (theme, `LogLevel`, `SaveGamelistsMode`), `/etc/emulationstation/es_systems.cfg`, `/opt/system/`, `/usr/local/bin/arkos_sd_daemon.sh`. To get EmulationStation's log, set `LogLevel` to `debug` in `es_settings.cfg`, restart, and read `~/.emulationstation/es_log.txt`. |
| Console clock | It runs hours ahead and has no real-time clock. Never order events by file time across the PC and the console. |

Start any deploy from a read-only state: use the documented dry run and a backup before a write. A request to install authorizes that scoped install once the prerequisites hold; it does not authorize an unrelated upgrade or a reboot. For the Rowstack front-end see [Rowstack](../../README.md).

## 6. The address changes

The console's address is not fixed. It changed when a Wi-Fi dongle was swapped for another of the same model, and SSH then timed out on the old address. Scan the subnet or set `CONSOLE_HOST` each session. To find the console again, scan the subnet for port 22 with a 3 s timeout, then try the `ark` login on each answer; other hosts answer port 22 too and refuse the login:

`python -c "import socket,concurrent.futures as c; f=lambda i:(lambda s:(s.settimeout(3),i if s.connect_ex(('<subnet>.%d'%i,22))==0 else None)[1])(socket.socket()); print([x for x in c.ThreadPoolExecutor(64).map(f,range(1,255)) if x])"`

Use 3 s: the same scan with 1.5 s returned nothing while the console was up. The scan returns the router and the other household hosts when the PC is on the right network and the console is off, and returns nothing when the PC itself has fallen off, so it also tells the two apart. The subnet and the console's current address are in the machines page.

## 7. Traps

- ⚠ Enable Remote Services is per boot. "Connection refused" after a reboot is that, not a failure.
- ⚠ The owner reboots the console to restart Row Stack: its Start menu offers Turn off and Restart, and both reboot the machine, with no row that restarts only the program. Every restart therefore loses remote access with the boot. A full reboot to Row Stack's list takes about 20 s, and Row Stack's own start inside that is about 4 s: do not read 20 s as a regression. Re-check SSH before every deploy step that follows a game, and expect to ask the owner to turn Remote access back on (Row Stack → Network → Remote access). `ssh.service` is deliberately never enabled at boot, so nothing on this console makes it survive a boot.
- ⚠ The PC's own Wi-Fi link drops too, and it looks identical to the console being off. Check `ipconfig` for an address on the console's subnet before blaming the device; reconnect with `netsh wlan connect` and wait a few seconds. A PC on the wrong network shows as a timeout on every port.
- ⚠ A deploy script that prints its file count before connecting makes a total failure look like progress: one printed "130 files, 494.3 KB" and then failed to connect, having uploaded nothing. Read the last line, not the first, and never trust an upload log alone.
- ⚠ Never write under `/roms/` when a union is mounted. Write under `/mnt/sd1_internal` or `/mnt/sd2_external`, so you know which card took the change.
- ⚠ Anything the PC copied from the card before the session may now be behind: after editing on the device, the mirror is stale until synced card to mirror. Say so on the device's state page.
- ⚠ The default login is ArkOS's stock one: change it on the device (Tools → Network → Change Password.sh) and set `CONSOLE_PASS` if you do.
- Sub-agent claims about the device are working assumptions: read a sub-agent's report against the session record before relaying it (one declared the console had not booted into Row Stack when it had).

## 8. Close

Whatever you changed on the device, close through keeping the device records: rewrite the device's state page, name the mirror-sync gap, and add a block to its recent window. The owner re-enables SSH next time; nothing you leave running survives a reboot.
