# Mona Desk

Mona runs the launcher, project terminals, music receiver, games and speech recognition on the Pi. The Mac can be off. Codex and Claude need internet access and use your signed-in accounts. Once you send a prompt the selected service can receive your prompt and relevant project content.

## Home screen

![Meadow](<../../outputs/Mona Desk/Home.png>) [Carousel](<../../outputs/Mona Desk/Carousel.png>) · [Day clock](<../../outputs/Mona Desk/Day.png>) · [Night clock](<../../outputs/Mona Desk/Night.png>)

Use ← → to choose an app and press ↵ to open it. From Projects, Spotify or Games press ↓ for PostHog or ↑ for Settings. Back on the launcher opens Mic & keys. Choose Settings → Home screen and use ← for Meadow or → for Carousel.

**[Automations](<../../outputs/Mona Desk/Automations.png>)** is one tap left from Projects. Press ↵ to open it. Use ← → to filter by Mona, Mac or Cloud, ↑ ↓ to browse, and ↵ for details. Back returns to the list. Mona checks its timers locally. Mac and Cloud schedules use local snapshots when configured. Optional local jobs are listed in `~/.local/share/mona-jobs/config/index.json` under `jobs`. Each entry has a systemd unit stem in `unit`, a display `name` and a `schedule`. Select a job to see the next trigger and the latest summary from `status/<unit>.json`. Keep these private files outside the repository.

Start with an empty list or configure a timer you already run. For example, put `{"jobs":[{"unit":"weekly-report","name":"Weekly report","schedule":"Friday at 10am"}]}` in the index to display `weekly-report.timer`. This only changes the display. It does not install or enable a timer. The optional `job_chats.py` helper saves a job conversation in the local Codex profile. Keep that profile outside your checkout, since tool outputs may include private material.

After one quiet minute the clock appears at 30% brightness or your usual level if it’s lower. Waking Mona restores your chosen brightness. During playback, a small player at the bottom shows the title, artist and song progress when available. Use ← → to change songs and ↵ to pause or resume when controls are available. After you pause, the player stays for eight seconds. Turn the dial to adjust volume. Tap Back to wake the display without sending a key to the active app.

Use your configured three keys together at the configured dial level to lock or unlock. Release all three between attempts. The idle clock leaves Mona unlocked. The lock screen keeps the daytime meadow and moonlit skyline, with a lock badge and live volume meter. It hides song details, transcripts and drafts.

[Day preview](<../../outputs/Mona Desk/Locked day.png>) · [Night preview](<../../outputs/Mona Desk/Locked night.png>)

- **Projects** keeps your existing checkouts, open terminals and unsent drafts available while you switch apps.
- **Spotify** without the local web player opens in AirPlay mode when the optional iPhone receiver is installed. Start a song on your iPhone, open Control Centre, tap the AirPlay icon in the audio panel and choose **Mona**. Use the password on Mona’s screen if prompted. The phone and Mona need to be on the same Wi-Fi. Adjust the dial for speaker volume. Back keeps active music playing and Undo disconnects. Before playback, Back closes the receiver.
- **Spotify Connect** is available with ↓ on the waiting screen. Choose **Mona** in Spotify’s Devices menu. [Spotifyd](https://github.com/Spotifyd/spotifyd) needs Premium and [some accounts cannot stream through it](https://github.com/librespot-org/librespot#readme). If tracks skip, press ↓ to return to AirPlay and use the iPhone audio panel. When playback controls appear, press ← → for previous and next and ↵ for play or pause. Some senders require the phone for controls.
- **Games** works offline. Choose **Daisy Dash** and steer with the arrows. Eat daisies and avoid the edges and your tail. Press ↵ to start, pause, resume or replay. In **Pairs**, move with the arrows and flip a card with ↵. Match all six pairs. Back leaves a round.
- **PostHog** shows events, unique people and pageviews for the last 24 hours. The bars show events in two-hour intervals. Use ← → to switch projects and ↵ to refresh. Press Undo to add a project. Choose EU or US, press ↵, open the displayed address and approve the matching code in your browser. Each [read-only login](https://posthog.com/docs/cli/migrating) connects one project. Device credentials stay outside the project terminals.

![Games on Mona](<../../outputs/Mona Desk/Games.png>)

### Optional local web player

Install Chromium with protected playback support, Xvfb, xauth, python3-xlib and python3-dbus. Keep a dedicated Chromium profile in `~/.config/mona-web` with directory permissions 0700. Sign into Spotify there yourself, then close the browser and create `.desk-enabled` in that profile. Keep this folder outside source control. Use the supplied Desk service and install `mona-web-player.service` alongside it. Reload the user service manager. The player starts on demand with an isolated local display on :77. It needs no remote viewing service.

Copy the `player` directory with Desk. Its large-print view runs only on the Spotify web player. It uses the controls rendered on the page and no Spotify developer token. A website change can affect this layout. Undo toggles the original view if needed. The stored browser profile includes the sign-in and may retain past searches.

Open Spotify. Use ↓ for AirPlay or ↑ for Browse. Enter pauses or resumes a song and ← → skip tracks from the player. Back returns from Browse to the player. Back again keeps the current track playing while you switch apps.

To shuffle an artist’s songs, say **“Hey Mona, play Adele”** or **“Hey Mona, shuffle Adele”**. Mona follows an exact artist credit to the artist’s page and starts Spotify’s regular shuffle. The player checks that shuffle is on and the current track credits the artist. Spotify controls the queue and may carry its shuffle setting into later playback.

For a specific song, say **“Hey Mona, play Golden Hour by JVKE”**. For a follow-up prompt, say **“Hey Mona, play a song”**.

Desk waits for a fresh search result and checks the media session for playback. A failed request does not automatically resume the previous song. On an unlocked screen you can use Enter to choose manually or Back to cancel a pending request. Locked playback requires both `locked_spotify` and `locked_public`.

For manual selection, hold TALK in Spotify and dictate the artist and song. Undo drops one word, TALK replaces the draft, and Back cancels. Enter submits the query. Pick an item with ↑ ↓ and press Enter to activate the highlighted control. Changing pages may interrupt playback. Suggestions from Codex stay as editable drafts.

[Song draft](<../../outputs/Mona Desk/Song request.png>) · [Example results](<../../outputs/Mona Desk/Selection.png>) · [Player](<../../outputs/Mona Desk/Player.png>)

### Optional services on a new Pi

The launcher, project picker and games work without either integration. Desk starts the receiver only when you open Spotify.

- Both receivers use Python D-Bus in the Desk environment with the Pico stereo sink selected in PipeWire. For iPhone audio, install [Shairport Sync](https://github.com/mikebrady/shairport-sync) with classic AirPlay, PulseAudio, Avahi, D-Bus and MPRIS support. On Debian arm64, extract the shairport-sync package and any missing runtime libraries under `~/.local/share/mona-apps/airplay/` so that the executable is at `usr/bin/shairport-sync` below it. Desk starts it on demand. Avoid a competing system-wide receiver. The first launch generates a local password in `~/.config/mona-desk/airplay.conf`. Keep this file private.
- For direct Spotify Connect, build spotifyd with PulseAudio and MPRIS for the Pi's installed OpenSSL version. For example, with Rust, pkg-config and the Debian development packages for PulseAudio, OpenSSL and D-Bus available, run `cargo install --locked --version 0.4.2 --no-default-features --features pulseaudio_backend,dbus_mpris spotifyd`. Install the resulting executable at `~/.local/share/mona-apps/spotifyd` and check that the Pico stereo sink is the default in PipeWire.
- Install the [PostHog CLI](https://posthog.com/cli) using `npm install -g hog` and make sure `hog` is on the service PATH. Desk uses `~/.config/mona-desk/posthog-projects/` with one private folder per login. For a new on-screen login the folder is also the CLI's XDG_CONFIG_HOME. Existing CLI logins using the default store can be selected with a separate posthog.json in each project folder. Keep all these files private.

## Local configuration

This export uses example settings. Keep real device preferences outside Git.

- Check out the project as `~/Projects/MonaMini` or create `~/.config/mona-desk/projects.json` with a map like `{"demo": "Demo"}`. Choose up to five Git directories directly under `~/Projects`. Global includes all of them.
- Set the Pi username in the example udev rule before installing it. The services expect the display, keypad and TALK helpers in the paths listed in the unit file. Desk uses Python, Pillow, evdev, tmux, bubblewrap, the voice dependencies and locally installed agent CLIs.
- The example lock uses level 12 and keys 3, 5 and 8. To change this, create `~/.config/mona-desk/unlock.json` with your own values, for example `{"level": 12, "keys": [3, 5, 8]}`. Use a level from 1 to 25 and three distinct physical keys, numbered 1 to 8 in reading order. Set the file mode to 600 and restart Desk. This is a keypad lock only.
- **Agent permissions**. This version launches both agents with automatic approvals. Read the terminal section before enabling the service. Use trusted checkouts and accounts.

## Use the eight keys

| Screen-side row | Back | ↑ | Undo | Hold TALK |
| --- | --- | --- | --- | --- |
| Near row | ← | ↓ | → | ↵ Enter |

1. On **Projects**, use ↑ ↓ for the project and ← → to choose Codex, Claude or Shell. Press ↵ to open the native terminal. **Global** opens `~/Projects` with all configured checkouts available. Each individual project opens with just its own checkout. Codex starts in the shared parent so the Mac SSH project for `~/Projects` groups new chats together. Inside Desk each individual Codex session sees only the selected checkout and its guidance. Use the checkout subdirectory for relative commands. Claude and Shell start in the checkout itself.
2. Hold **TALK** and release to draft. Check the words before pressing ↵ once to send. Hold TALK again to add words. Undo cancels a recording in progress. Each recording lasts up to 90 seconds.
3. **Undo** deletes the final word of a draft. When the draft is empty, pressing it opens **Commands**. The label changes as you type. To open Commands while keeping a draft, tap ←. Choose **Type** for the on-screen keyboard. Use arrows and ↵ to type, TALK for the next page, ⌫ for one character, and Back to finish editing.
4. In the terminal, ↑ ↓ scroll the output. In Commands and in detected Codex and Claude menus, ↑ ↓ move the highlight, ↵ selects, and **Back** dismisses the current menu. Use **/ list** for the agent’s own command list. Use **Arrow keys** to send the arrows to a program whose menu isn't recognised, then Back for Escape or ↵ to select and return to scrolling. **Paste** transfers a draft to the native input without pressing Enter. **Ctrl C** interrupts a running command.
5. From a shell history view, Back restores live output. Back at the terminal returns to Projects. Each terminal stays open until the program exits or Mona Desk stops. Green dots mark open terminals. Avoid editing the same files concurrently. From a project row, Back returns to the home screen.

## Morse in the live terminal

Hold **Back** for 0.65 seconds or choose **Commands → Morse**. Decoded characters go straight into the selected terminal, including any command prompt or menu filter. Any separate voice draft stays untouched. Shell and agent shortcuts can take effect immediately.

- Tap ← for a dot or hold for at least 0.25 seconds for a dash. Pause for 0.65 seconds to finish a letter. A slash is `-..-.`.
- While there are marks, ↵ finishes just that character. With no marks pending, ↵ sends Enter to the program. Use ↑ ↓ to select a suggestion, Back to dismiss.
- Tap → for space or hold for uppercase. Tap TALK to erase one mark or character. Hold TALK to peek at the chart and use ↑ ↓ to change chart pages.
- Undo erases one pending mark, then sends Ctrl-W for a typed word, or opens Commands if empty. The program decides how Ctrl-W handles punctuation.
- Back with no menu open leaves Morse. No Enter is sent. Hold Back to toggle Morse even while a native menu is visible.

## Settings and volume

From **Global**, press ↑ and ↵ to open **Settings**, or use the Settings tile in Commands. Choose a row with ↑ ↓ and adjust with ← →. Back closes Settings. Press ↵ on **Lock now** to lock the screen and keypad. On **Wake word**, ↵ toggles hands-free mode. On the brightness and volume rows, ↵ returns to the previous view. Brightness scales the image from 20% to 100%, initially 70%. The backlight stays on. Preferences save automatically to `~/.config/mona-desk/display.json`.

Locking keeps running sessions and drafts in memory. The lock survives a Desk restart, but live sessions and drafts do not. Unlocking returns to the home screen. The local lock only guards the display and keypad. It does not restrict SSH or stop background processes.

Turning or clicking the Pico knob shows its 1–25 volume level or mute state for 1.6 seconds. Settings has a live meter and a switch for the pop-up. Desk automatically saves the level in `~/.config/mona-desk/volume.json` when the knob changes. It restores the level as Desk starts and whenever the keypad reconnects. Mute remains a hardware toggle and clears when the Pico loses power.

On a fresh Pi install, install `alsa-utils`, place `75-mona-dial.rules` in `/etc/udev/rules.d/` with OWNER set to the Desk user, reload udev rules and reconnect the Pico. Install `dial.py` and `volume.py` with the updated Desk unit. Desk reads the vendor status without taking over the USB audio or keyboard interface. Run `python3 test_volume.py` to exercise power cycles without changing live sound.

### Quiet speakers

Check your iPhone’s AirPlay volume first. The Pi’s main stereo output can stay at 100%. The Pico 2 Keypad starts at 25 after a power cut and its USB dial status is read-only. Desk uses the separate USB master (`PCM,1`) to make up the difference between that raw reading and the remembered level, at 2 dB per step. The display and lock use the effective level. Clockwise turns at the top of the Pico’s range still count and return the master to 0 dB at 25. Leave that master to Desk, even if it looks low in `amixer -c Keypad scontents`.

## What runs on the Pi

Desk uses the local checkouts configured under `~/Projects`. It never pushes, deploys or pulls changes automatically. Install any dependencies and local configuration required by each project.

Each project and agent has a separate native terminal served by a private tmux instance. The selected pane is read while the program runs, so output appears progressively. A persistent tmux control connection handles navigation and pane snapshots. Pasted drafts stay on stdin. Desk refreshes the active pane as soon as it sends a key or changes the scroll position, then watches briefly for delayed output. Agent terminals keep a 160 ms pause between a paste and Enter so they can finish processing the paste. Drafts stay in memory until the app stops. Use the agent’s /resume command for previous native conversations. Codex launches with `--yolo` and Claude with `--dangerously-skip-permissions`. They can edit and delete files, run commands and access the network without additional tool approval. These flags apply only to Mona Desk. Each isolated filesystem exposes the selected projects and agent profile. The shell gets no provider profile. Host SSH keys, the WhatsApp login and Mona device config stay outside these mounts. Global is a projects view running as the normal Pi user. Use only trusted code.

For the underlying options see [Codex approvals](https://developers.openai.com/codex/agent-approvals-security/) and [Claude Code permissions](https://code.claude.com/docs/en/permissions).

## Hey Mona

![Home screen with wake detection ready](<../../outputs/Mona Desk/Hey Mona.png>)

Open **Settings → Wake word**. Use ← for off, → for on, or ↵ to toggle. New installs default to off. On an unlocked screen, say the wake phrase. The launcher shows a green dot when ready. Say “Hey Mona, what time is it?” or “Hey Mona, which projects have uncommitted changes?” Pause briefly at the end. The answer appears on the LCD and plays through the Pico. Press **Back** to stop, or **↑ ↓** to scroll a longer answer. When Mona asks a question and the screen shows **Listening for your reply**, start speaking within seven seconds. There is no need to repeat the wake phrase. Silence, Back, “never mind” or a completed answer ends the conversation. After three follow-ups, use the wake phrase again.

On detecting the wake phrase, Desk asks the current music player to pause while unlocked or when locked Spotify is enabled. It resumes that same track after the conversation if it was playing before. A song request replaces the old track. “Hey Mona, pause the music” leaves it paused. Remote sources such as AirPlay need to expose media controls. A false wake can interrupt audio briefly.

[Wake settings](<../../outputs/Mona Desk/Wake settings.png>) · [Spoken answer](<../../outputs/Mona Desk/Voice reply.png>)

- **Microphone.** The hands-free mic path reduces low rumble, amplifies quiet speech by up to 2.5× and compresses loud peaks. Its speech threshold adapts to the room. Vosk listens locally with a short rolling buffer. Moonshine independently checks the wake phrase on the Pi. Without a speech key it also transcribes the question. The assistant discards the audio and does not add it to the TALK replay buffer. Listening continues across apps and the idle clock. It pauses during TALK, replay and spoken responses. By default it also pauses during keypad lock. To stop the receiver, open Spotify and press Undo.
- **Privacy.** Anyone in earshot can ask a question, including one about private projects. False activations are possible. The question text and relevant project material can go to Codex using the signed-in account. The answer is spoken aloud. Switch off the wake word or lock the display for privacy.
- **Games.** Ask “Hey Mona, what games do you have?” Mona reads the same list as the Games menu and skips the Codex call for the answer. The optional cloud speech service still handles transcription and playback.
- **Choosing a source.** Codex gets the spoken question, the London clock and a set of read-only tools. It decides whether to check a personal source and which dates to use. You can ask about plans and availability without naming an app. Each wake has a fresh, ephemeral thread, including any clarifying questions. Private lookup results can go to Codex and the resulting spoken answer can go to the speech provider.
- **Live information and projects.** Codex can request a separate live web search for public questions, or a read-only project session for local files. Only the latter sees the Global projects and their Git directories. Neither accepts connector results. Use a new wake to switch from a connector to web or project search. Use the keyboard for edits.
- **Calendar.** The calendar tool reads the primary and visible selected Google calendars in London time, up to 62 days per query. It skips cancelled and declined events, flags incomplete results, and returns titles, time ranges and availability without descriptions, attendee lists or event IDs.
- **Optional access.** Store device choices outside the repository in `~/.config/mona-desk/voice-access.json` with mode `0600`. Each option defaults to off. Set `posthog` to `true` for the signed-in dashboard’s 24-hour totals and `connected_reads` to `true` to allow the listed read operations in `connected_reads.py`. These cover Google Drive, Contacts, GitHub, Vercel, Pages, Sites and automation lookups where connected. Anyone near the unlocked device can ask to hear private material.
- **Locked voice.** With `locked_public` set to `true` and Wake word on, locked Mona answers general questions, including weather and time. Set `locked_summary` to `true` to allow combined unread totals and busy times. Set `locked_calendar_titles` to `true` to use the same calendar view as unlocked, including private titles if enabled. Anyone nearby can hear them. Set `locked_spotify` to `true` for spoken Spotify requests, including “play a song” followed by the title. Anyone nearby can request or pause music. An ordinary question pauses Spotify and resumes the same track afterwards. Only a direct spoken play request or an answer to the song prompt can start a match. Spotify stays in the background. Locked voice never has email search or message contents, files, contacts, project access or analytics. The display shows status only. Locking and unlocking cancel the old conversation. Restart Desk after changing the lock policy.
- **Spoken titles.** Private and confidential events are announced as “Private event” by default. To include their titles, set `speak_private_titles` to `true` in `~/.config/mona-desk/calendar.json` on the device. Anyone near an unlocked device can hear the reply. Cloud speech receives the spoken text when enabled.
- **Inbox counts.** Ask “Hey Mona, how many unread emails do I have?” Add an account name for one inbox. For counts, Desk uses `gmail.list_labels` for INBOX and reports unread messages, counting each message in a thread separately. If a lookup fails it reports that inbox as unavailable. The counts tool fetches no message text. Set `mail_content` to `true` in `voice-access.json` for separate read-only Gmail search and message body tools while unlocked. These use account aliases and omit attachments. Selected messages can go to Codex. Cloud speech receives the spoken questions and replies.
- **Opt in to counts.** Link Gmail in the same Codex account used on the Pi. Under the Desk user, create a private `~/.config/mona-desk/inboxes.json` file with permissions `0600`. Map short spoken names to Gmail link IDs from the connected account metadata, for example `{"Personal":"link_example"}`. Keep the file outside the repo. Remove it to turn off spoken counts. Only configure accounts whose unread totals can be heard by anyone near the unlocked launcher.
- **Setup.** Install `handsfree.py`, `voice_tools.py`, `connected_reads.py`, `agenda.py`, `analytics.py`, `inboxes.py`, `games.py` and `eleven.py` next to `desk.py`, `prefs.py`, `view.py`, `replay.py` and `speech.py`. It uses the existing Vosk model, Moonshine Medium, PipeWire, Bubblewrap and signed-in Codex CLI. For offline speech output or cloud fallback, Moonshine Voice downloads the Piper `piper_en_GB-cori-medium` voice on first use. Keep the model cache outside the repository. If audio is unavailable the answer stays on the LCD. The launcher prepares a fresh, ephemeral Codex session over a local pipe while it waits for a wake word. The installed CLI must support the voice model selected in `handsfree.py`. Desk needs app-server dynamic tool support. If the session fails, it does not forward the question to the web. Run `python3 test_voice_tools.py` for voice isolation and `python3 test_agenda.py` for calendar boundaries. Run `python3 test_handsfree.py` for offline controls, `python3 test_conversation.py` for interruptions and replies, `python3 test_web_player.py` for selection and `python3 test_wake_audio.py` for synthetic speech checks with the Desk Python environment and espeak-ng. These tests send no prompts.

### Optional ElevenLabs speech

The **Hey Mona** mode uses this integration, including public questions when locked if enabled. It needs Python 3.11 or later, `websockets>=15` in the Desk environment and an ElevenLabs key with speech-to-text and text-to-speech access. Place the key alone in `~/.config/mona-desk/elevenlabs.key` under the Desk account. Use mode `0700` for that directory and `0600` for the file. Desk ignores symlinks, files with other owners and files that grant group or public permissions. Keep keys out of Git, service variables and terminal arguments. Remove the file to switch back to local speech on the next request.

The Pi verifies the wake phrase and estimates where it ends. When it detects more speech, it sends audio from that boundary to [Scribe v3 Live](https://elevenlabs.io/docs/api-reference/speech-to-text/v-1-speech-to-text-realtime). During a follow-up window, the mic checks for speech locally. Once speech is detected, the same service receives the reply audio, which can include nearby voices. The LCD shows provisional words. For questions needing Codex, Desk sends the final transcript to a read-only session. Replies, which may contain project information, go to [ElevenLabs Flash v2.5](https://elevenlabs.io/docs/api-reference/text-to-speech/stream) for streaming playback in Jessica’s voice, with the pace set to 94% and speaker boost off. Usage counts against the ElevenLabs account. False wakes and imperfect word boundaries are possible. **Back** stops the request but cannot recall audio already sent.

If transcription fails, Mona retries on the Pi. If voice synthesis fails before playback begins, it uses the local voice. Codex still needs internet access. TALK dictation, the mic test and snippet replay stay local. Run `python3 test_eleven.py` in the Desk environment to exercise the wake gate, key access, cancellation and fallbacks with a simulated speech service.

## Mic & keys

![Mic tester with a sample recording](<../../outputs/Mona Desk/Mic test.png>)

Press **Back** on the app launcher. Hold **TALK** and speak, then release. The tester shows the words, a waveform, the clip length and all eight key indicators.

- **Enter ↵** plays the most recent TALK clip on the Pico speakers. Press again to stop. The tester never sends a prompt.
- **←** clears the recording. **Undo** removes the last word of the test transcript. **↑ ↓** scroll the text.
- **Back** stops replay and returns to the launcher. Starting another recording stops playback first.

The last clip can come from a project or the tester. It stays in RAM for up to one recording of 90 seconds, including recordings without recognised words. Starting another recording, locking, disconnecting the keypad or restarting Desk clears the previous audio. The tester plays the original audio without the extra silence or gain used for recognition.

## Voice and dictation

The Pico mic feeds [Moonshine Medium Streaming](https://github.com/moonshine-ai/moonshine) locally in English. Model files live under `~/.local/share/mona-desk-voice`. Words update as you speak and can change briefly after release. Wait for **Draft** before correcting the last word. If the new model fails to load, the launcher keeps the earlier Vosk recognizer as a fallback. Desk lifts quiet speech, adds a short silent lead-in and tail to the decoder and supplies local project names as recognition hints. Capture still ends on release. The app never writes microphone audio to disk.

Update the Python modules together, including `replay.py`, `connected_reads.py`, `voice_tools.py` and `job_chats.py`. Install PipeWire’s `pw-record`, `pw-play` and `pw-dump` tools. Run `python3 test_replay.py` in the Desk environment to check the controls without recording or playing sound.

## Maintenance

The launcher is a user service called `mona-desk.service`, enabled at startup. If a provider needs signing in again, open **Sign in on Mona.command** on the Mac. The app rechecks credentials automatically.

To see its status on the Pi, use `systemctl --user status mona-desk.service`. To return to the previous standalone display if ever needed, first finish any tasks and save your drafts. Run these commands on the Pi one at a time.

```sh
systemctl --user disable --now mona-desk.service
systemctl --user enable --now mona-talk.service
```

The previous standalone app retains its original USB mic setting. To restore the project picker, stop and disable mona-talk, then enable and start mona-desk. The separate mona.service does not need a restart.
