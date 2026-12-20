# Mona Desk

![Mona home screen](Home.png)

Use ← → to choose an app and press ↵ to open it. From Projects, Spotify or Games press ↓ for PostHog or ↑ for Settings. Back on the launcher opens Mic & keys. Choose Settings → Home screen and use ← for Meadow or → for Carousel.

**[Automations](<Automations.png>)** is one tap left from Projects. Press ↵ to open it. Use ← → to filter by Mona, Mac or Cloud, ↑ ↓ to browse, and ↵ for details. Back returns to the list. Mona checks its timers locally. Mac and Cloud schedules use local snapshots when configured.

After one quiet minute, the clock appears at 30% brightness or your usual level if it’s lower. Waking Mona restores your chosen brightness. If music is playing, look for the player below the [day](<Music day.png>) or [night](<Music night.png>) clock. When the controls are visible, use ← → to change songs and ↵ to pause or resume. You have eight seconds to resume before the player disappears. Turn the dial to adjust volume. Tap Back to wake the display without sending a key to the active app.

Use your configured three keys together at the configured dial level to lock or unlock. Release all three between attempts. The idle clock leaves Mona unlocked. Look for the padlock above the time to confirm Mona is locked. The [meadow](<Locked day.png>) and [night skyline](<Locked night.png>) stay visible while song details and drafts stay hidden.

- With the local web player set up, say “Hey Mona, play Golden Hour by JVKE” for automatic playback. To shuffle an artist’s songs, say “Hey Mona, play Adele”. For a manual search, hold TALK in Spotify and say the title. Check the [request](<Song request.png>) and press Enter to search. Use ↑ ↓ to [choose](Selection.png) and Enter to play. Back opens the [player](Player.png). Enter pauses or resumes, ← → change tracks, ↑ browses, and ↓ opens AirPlay.
- For AirPlay, play music on your iPhone. On the same Wi-Fi, open **Control Centre → AirPlay → Mona** and enter the password shown on Mona if asked. Turn the knob for volume or press it to mute. Mona remembers the level when you switch it off. Mute resets when the keypad loses power. If the music is quiet with the knob turned up, check the iPhone’s AirPlay volume too. Back keeps music playing. Undo disconnects. Press ↓ before playback to switch to Spotify Connect.
- In Games, steer with the arrows in **Daisy Dash** or press ↵ to flip cards in **Pairs**.
- In PostHog, use ← → to switch projects, ↵ to refresh or Undo to add a read-only login.

Enable **Settings → Wake word**. On any unlocked screen, try “Hey Mona, what do I have on today?” for the agenda, “Hey Mona, what games do you have?” for the Games menu or “Hey Mona, what’s the weather in London?” for a live search. With inbox counts configured, ask “Hey Mona, how many unread emails do I have?” Use the Codex terminal for individual messages. Pause for the spoken answer. **Back** stops the reply. Anyone nearby can ask about your projects or schedule. Project files are read-only in this mode. Questions and relevant project content can go to Codex. When [ElevenLabs speech](../../work/project-desk/README.md#optional-elevenlabs-speech) is enabled, it receives question audio after the local wake check and the reply text for playback. Lock Mona or turn the setting off for privacy.

Press **Back** on the home screen for [Mic & keys](<Mic test.png>). Hold **TALK** to record. Press **↵** to play or stop the last clip, **←** to clear its audio or **Undo** to remove one word. The latest TALK clip, including one from a project, stays in memory until cleared, replaced, locked, disconnected or restarted.

Use the [current control guide and local setup](../../work/project-desk/README.md) for the terminal, live dictation, Morse input, settings and lock. Choose local projects before starting the service. The optional sign-in helper uses an SSH alias supplied through `MONA_SSH_HOST`.

The standalone dictation and Desk services share the keypad and display. Run only one at a time. To check Desk on the Pi, run `systemctl --user status mona-desk.service`. For the original dictation service, stop Desk first and start `mona-talk.service`.
