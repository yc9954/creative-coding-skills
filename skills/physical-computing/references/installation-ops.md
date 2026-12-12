# Running an installation for weeks

- **Autostart and restart**: a systemd unit with `Restart=always` and `RestartSec=` restarts the app
  after any exit. With `Type=notify` + `WatchdogSec=` the app must send `WATCHDOG=1` through sd_notify
  regularly, or systemd kills and restarts it. Template: `pi/installation.service`.
- **Kiosk display**: boot to a fullscreen app or a browser in kiosk mode; hide the cursor; turn off
  screen blanking; schedule a nightly reboot if the hardware tolerates it.
- **Show control**: drive everything from one clock or cue list (OSC or MIDI from a laptop, QLab,
  TouchDesigner, or a Python script) so projection, sound, light and motors stay in sync.
- **Fail safe**: on a lost sensor or network, fade to a calm idle state instead of freezing.
  Sequence numbers in serial frames and steady OSC/DMX resend rates make drops visible and harmless.
- **Logging**: write a rotating log with timestamps of crashes, dropped frames and sensor ranges;
  read it after opening night to tune thresholds.
- **Power**: separate supplies for logic, LEDs and motors; common ground; fuses; label every cable.
- **Remote access**: keep SSH or a remote desktop on the venue network only if the venue allows it,
  and change default passwords on every device.
