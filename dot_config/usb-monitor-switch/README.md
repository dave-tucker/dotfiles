# USB-driven monitor switching

Watches Glorious GMMK Pro (320f:5044) once a second. After a two-second
stable departure, runs the configured command. No action at startup, on probe
errors, or on arrival. Failed commands retry up to three times; a reversal
cancels retries. Both machines must be awake, logged in, and connected to the
monitor. This is not a hardware KVM: a keyboard unplug or USB reset can also
trigger switching, and short switches between polls can be missed.

## Commission the monitor first

Linux EDID identifies MSI MAG 341CQ X28. Enable DDC/CI in its OSD, and disable
automatic input selection if it competes with these commands. Install ddcutil
using the distro package manager. Load i2c-dev if needed and grant your user
access to the monitor's /dev/i2c-* device using your distro's ddcutil/udev
rules (no world-writable devices or root service required).

Run `ddcutil detect`, then `ddcutil --display 1 capabilities` and
`ddcutil --display 1 getvcp 60`. Replace display 1 with the intended monitor;
a stable `--sn SERIAL` selector is preferable if the monitor exposes one.
Confirm DP and USB-C values by selecting each input manually and reading VCP
60. On this monitor, DP is confirmed as 0x0f (15), and USB-C as 0x10 (16)
(the latter read with m1ddc while USB-C was selected). The monitor advertises
USB-C as DisplayPort-2. Test manual switching before enabling services.

On an Apple Silicon Mac, install m1ddc (for example `brew install m1ddc`),
then run `m1ddc display list` and `m1ddc display 1 get input`.
Use a display UUID instead of 1 where possible. Intel Macs need a different
DDC backend, such as BetterDisplay's CLI; configure its argv instead.

Verify commands while that machine's video input is ACTIVE first. Departure
mode lets the currently active machine hand over before losing DDC access.
Some monitors stop accepting writes on inactive ports, others cannot switch
inputs through DDC at all. A successful process exit isn't proof of a switch.
If commands fail on active ports, these services cannot fix that limitation.

## Per-machine configuration

Apply these dotfiles with chezmoi. Keep machine-specific settings in
`~/.config/usb-monitor-switch/config.local.json` (unmanaged, preserved by apply).
It overrides keys in config.json. Command is an argv array, not shell code.
The managed defaults select USB-C on Linux departure and DP on Mac departure.
Linux selects by monitor model; macOS defaults to display 1 (override with its
UUID if you have multiple displays). The Mac command uses `/usr/bin/env m1ddc`;
the LaunchAgent explicitly supplies Homebrew and mise paths.

Linux override example:

```json
{"command": ["/usr/bin/ddcutil", "--model", "MAG 341CQ X28", "setvcp", "60", "0x10"]}
```

Mac override example (adjust executable location):

```json
{"command": ["/opt/homebrew/bin/m1ddc", "display", "1", "set", "input", "15"]}
```

Run `python3 ~/.local/bin/usb-monitor-switch --probe` on each machine, then
press the USB switch and run it again: expect present then absent. This also
verifies macOS ioreg detection for your hardware. Python 3 is required on both
machines; the launch agent includes mise shims and Homebrew on its PATH.

Start in a terminal with `python3 ~/.local/bin/usb-monitor-switch`, switch USB,
and confirm the display follows in both directions before enabling services.
Chezmoi enables/reloads the service through its run-on-change hook on apply.
Stop the service first if testing the watcher manually.

## Services

`chezmoi update` installs and activates the appropriate service automatically.
Changes to the managed watcher, config, or service definitions reload it.
Local config overrides require a manual restart. The commands below are for
manual management or troubleshooting.

Linux (user service, no sudo):

```sh
systemctl --user daemon-reload
systemctl --user enable --now usb-monitor-switch.service
journalctl --user -u usb-monitor-switch.service -f
```

macOS (logged-in user's LaunchAgent):

```sh
mkdir -p ~/Library/Logs
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/local.usb-monitor-switch.plist
launchctl kickstart -k gui/$(id -u)/local.usb-monitor-switch
```

Mac logs: `~/Library/Logs/usb-monitor-switch.log`. After config changes restart
the Linux service or kickstart the Mac agent. To disable, use
`systemctl --user disable --now usb-monitor-switch` or
`launchctl bootout gui/$(id -u)/local.usb-monitor-switch` respectively.

If departure mode isn't reliable but inactive-port DDC works, set `trigger` to
`arrival` on BOTH hosts and change each command to select its OWN input.
Do not mix strategies: commands from opposing hosts could race.
Sleep/wake may resemble USB departure/arrival; the monitor's manual input
selector remains the recovery path.
