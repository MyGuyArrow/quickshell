# quickshell island

A Dynamic Island for [Quickshell](https://quickshell.org) on Hyprland ([Omarchy](https://omarchy.org)). It replaces the Omarchy bar, OSD and panels.

Three shapes sit at the top of the screen, and a fourth on its own in the right-hand corner:

- **Left dot: media.** Hover to open the player.
- **Centre pill: workspaces, clock, tray.** Hover for a bigger time, the month calendar, weather and a keep-awake switch. The second page holds notifications and do-not-disturb.
- **Right dot: battery and connectivity.** Hover for Wi‑Fi, Bluetooth, audio devices, screen and keyboard brightness, fan profile, lid LEDs, refresh rate, dGPU power and power actions.
- **Corner dot: the AI pet.** Asleep when no agent is working, trotting while one is, waving when one needs an answer. Its ring is the slowest task that can be measured. Hover for every agent, the model it is on, what it is doing, and the progress and time left of what it has running.

When a panel opens it turns into macOS Tahoe-style glass. Its colours come from the active Omarchy theme (`~/.local/state/omarchy/current/theme/colors.toml`), in both light and dark mode.

## Install

```sh
git clone https://github.com/MyGuyArrow/quickshell ~/.config/quickshell
quickshell
```

It needs Quickshell 0.3+, SF Pro Text and JetBrainsMono Nerd Font.

The controls call ordinary command-line tools: `nmcli`, `brightnessctl` and `powerprofilesctl`. Some controls are specific to the ASUS ROG Zephyrus G16 and hide or do nothing on other machines: `asusctl` for the Slash LEDs, `/usr/local/bin/dgpu`, and the `fanstat` / `refresh-rate` helpers.

Weather comes from wttr.in. To add extra places, list them one per line in `weather-places`.

## AI pet

`ai-tasks` reads Claude Code's session files and the output of its background tasks, Codex's session logs and Hermes's database, and names the model each is on. Any other agent (Pi, Gemini, OpenCode and so on) shows up while it runs inside [herdr](https://github.com/herdrdev/herdr), without its model. Codex and Hermes stay listed while open; idle Claude sessions do not, because background ones pile up. A prompt waiting for permission is only noticed inside herdr. Nothing leaves the machine.

A time left appears only where there is something to measure: a background task whose output prints a percentage that rises (`curl`, `hf download`, `ninja`, most builds), or a download whose size it has been told:

```sh
ai-tasks watch <background task id, or any name> <total bytes> <file or glob>
```

Anything else shows how long it has been going. An agent thinking has no measurable end.

## Notifications

The island owns `org.freedesktop.Notifications`, so turn off Omarchy's plugin by adding `omarchy.notifications` to `disabledPlugins`. To drive the OSD from rebound keys, call it over IPC:

```sh
qs ipc call island osd …
```

A notification that reaches the pill plays the freedesktop `message.oga` through `pw-play` (`dialog-warning.oga` when critical); `notifSounds` at the top of `Island.qml` switches that off.

## Notification summaries

A notification too long for the pill is rewritten to fit by a small model running on this machine; nothing is sent anywhere. It is held back until the rewrite is ready (about half a second), then shown whole. It needs [Ollama](https://ollama.com) running for the user and the model pulled:

```sh
ollama pull granite4.1:3b
systemctl --user enable --now ollama   # a user unit that runs `ollama serve`
```

The model is used only on mains power and only while nothing else wants the graphics card: a Steam game, other programs holding 3 GB of video memory, or one process loading the card heavily (`gpu-busy` reads this every five seconds). While both hold, the model stays loaded (about 2.3 GB of video memory); otherwise it is unloaded and long notifications are cut off. `qs ipc call island model` says which.

Without it the island works as before and long notifications are cut off. `notifSummaries` and `notifModel` at the top of `Island.qml` switch it off or change the model.

## Files

| | |
|---|---|
| `shell.qml` | picks the screen and builds the island on it |
| `Island.qml` | the island |
| `gpu-busy` | what else is using the graphics card, for the summary model |
| `ai-tasks` | what the AI agents are doing, for the pet |
| `Calendar.qml`, `Pet.qml`, `RoundedImage.qml` | components |
| `PRODUCT.md`, `DESIGN.md` | what it is for and the design system |
| `test-island.py` | end-to-end checks against the running island |
| `test-ai-tasks.py` | checks of `ai-tasks` against a made-up home folder |

## Credits

Built by [MyGuyArrow](https://github.com/MyGuyArrow) with [Claude Code](https://claude.com/claude-code) as collaborator.
