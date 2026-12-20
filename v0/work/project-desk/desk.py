#!/usr/bin/env python3
"""Mona Desk. Voice questions stay separate from keyboard-driven terminals."""

import asyncio
import errno
import json
import logging
import signal
import time
from contextlib import suppress
from pathlib import Path

import talk
from talk import KEYS, ev, find_pico, log

import analytics
import dial
import engine
import games
import handsfree
import jobs
import morse
import prefs
import replay
import speech
import spotify
import view
from console import Pane, Server
from engine import PROJECTS

BACK, UP, UNDO, TALK, LEFT, DOWN, RIGHT, ENTER = range(8)
HOLD_BACK = 0.65
def lock_config():
    # Read private settings from the device. Only demonstration values ship.
    path = Path.home() / ".config/mona-desk/unlock.json"
    if not path.exists():
        return frozenset((LEFT, UNDO, ENTER)), 12
    values = json.loads(path.read_text())
    keys, level = values["keys"], values["level"]
    if (not isinstance(keys, list) or len(keys) != 3
            or any(type(k) is not int or not 1 <= k <= 8 for k in keys)
            or len(set(keys)) != 3 or type(level) is not int or not 1 <= level <= 25):
        raise ValueError("Invalid local lock settings")
    return frozenset(k-1 for k in keys), level


UNLOCK_KEYS, UNLOCK_LEVEL = lock_config()


def pop_word(phrases):
    """Remove one whitespace-delimited word, even across dictation segments."""
    while phrases:
        parts = phrases.pop().rsplit(None, 1)
        if not parts:
            continue
        if len(parts) == 2:
            phrases.append(parts[0])
        return True
    return False


class Desk(talk.Screen):
    def __init__(self, server=None, settings=None):
        super().__init__()
        self.i = self.agent = 0
        self.ready = [None, None]
        self.listening = False
        self.threads = {
            (i, a): Pane(i, a) for i in range(len(PROJECTS)) for a in range(3)
        }
        self.server = server or Server()
        self.voice = None
        self.assistant = None
        self.replay = replay.Replay()
        self.tasks = set()
        self.terminal_refresh = asyncio.Event()
        self.page = self.choice = self.pos = 0
        self.last_agent = 0
        self.morse = morse.Morse()
        self.back_timer = None
        self.idle = False
        self.idle_pause_until = 0
        self.last_input = time.monotonic()
        self.lock_candidate = {}
        self.lock_timer = None
        self.swallowed = set()
        self.settings = settings or prefs.Settings()
        self.mode = "locked" if self.settings.locked else "apps"
        self.app = self.main_app = self.game = 0
        self.round = None
        self.music = spotify.Music()
        self.song = None
        self.song_input = False
        self.song_status = ""
        self.dashboard = analytics.Dashboard()
        self.jobs = jobs.Page()
        self.reset_chord()
        self.menu_origin = "terminal"
        self.focus_settings = False
        self.volume = None
        self.popup_until = 0

    @property
    def t(self):
        return self.threads[self.i, self.agent]

    def restore(self):
        # The old framebuffer can contain a terminal. Keep the locked
        # image on the LCD during a service stop or restart.
        if self.settings.locked:
            self.previous = b""
        super().restore()

    def frame(self):
        image = view.render(self)
        if (
            self.mode not in ("settings", "locked")
            and self.volume
            and self.settings.indicator
            and time.monotonic() < self.popup_until
        ):
            view.volume_popup(image, self.volume)
        clock_visible = self.idle and not (self.assistant and self.assistant.active)
        return self.settings.apply(image, idle=clock_visible)

    def dial_update(self, value):
        previous, self.volume = self.volume, value
        if previous is not None and value != previous and not self.idle_track():
            self.activity()
        if self.mode == "locked":
            # Wait for a fresh hardware sample after release, even if the
            # level appears unchanged. Never trust a stale USB reading alone.
            if not self.at_unlock_level():
                self.reset_chord()
            elif self.chord_complete and not self.held:
                self.reset_chord()
                self.settings.locked = False
                self.settings.save()
                if self.settings.error:
                    self.settings.locked = True
                else:
                    if self.assistant:
                        self.assistant.cancel()
                    self.focus_settings = False
                    self.mode = "apps"
                    self.app = 0
                self.paint()
                return
            if previous != value:
                self.paint()
            return
        if previous == value:
            return
        if value is None:
            self.popup_until = 0
        elif (
            previous is not None and self.settings.indicator and self.mode != "settings"
        ):
            self.popup_until = time.monotonic() + prefs.VOLUME_SECONDS
        if self.mode == "settings" or previous is not None:
            self.paint()

    def open_settings(self):
        self.settings.return_to = self.mode
        self.settings.index = 0
        self.mode = "settings"
        self.popup_until = 0

    def activity(self):
        self.last_input = time.monotonic()
        self.idle = False
        self.idle_pause_until = 0

    def idle_track(self):
        if not self.idle or self.mode == "locked" or self.music.error:
            return None
        track = self.music.track
        if track.title and (track.playing or time.monotonic() < self.idle_pause_until):
            return track
        return None

    def idle_music_key(self, key):
        track = self.idle_track()
        if not track or not track.controls or key not in (LEFT, RIGHT, ENTER):
            return False
        if key == ENTER:
            action = "Pause" if track.playing else "Play"
            # Leave the play button available briefly after an intentional pause.
            self.idle_pause_until = time.monotonic() + 8
        else:
            action = "Previous" if key == LEFT else "Next"
        self.swallowed.add(key)
        self.schedule(self.music.update(self.music.process, action, self.paint))
        return True

    def poll_music(self):
        now = time.monotonic()
        if self.idle_pause_until and now >= self.idle_pause_until:
            self.idle_pause_until = 0
            if self.idle and not self.music.track.playing:
                self.paint()
        if self.mode == "locked" or now < self.music.due:
            return
        if self.idle:
            if not self.music.process and not self.music.web:
                return
        elif self.mode != "spotify" or not self.music.process:
            return
        self.music.due = now + 3
        self.schedule(self.music.update(self.music.process, None, self.paint))

    def update_idle(self):
        if self.idle or self.mode == "locked" or self.held or self.voice.pending or self.replay.playing:
            return
        if self.assistant and self.assistant.active:
            return
        if self.mode == "dash" and self.round.state == "Playing":
            return
        if time.monotonic() - self.last_input >= 60:
            # A track last seen in the full player may have changed meanwhile.
            if self.mode != "spotify":
                self.music.track = spotify.Track()
                self.music.due = 0
            self.idle = True
            self.paint()

    def lock(self):
        self.settings.locked = True
        self.settings.save()
        if self.settings.error:
            self.settings.locked = False
            return
        self.activity()
        self.cancel_hold()
        self.song = None
        if self.music.web and self.music.process:
            self.music.process.close_view()
        self.pause_game()
        if self.assistant:
            self.assistant.cancel()
        if self.voice.pending:
            self.voice.release(cancel=True)
        self.popup_until = 0
        self.replay.clear()
        self.mode = "locked"
        self.reset_chord()

    def settings_key(self, k):
        if k == ENTER and self.settings.index == 2:
            self.lock()
        elif k == ENTER and self.settings.index == 3:
            self.settings.adjust(not self.settings.wake)
        elif k in (BACK, ENTER):
            self.mode = self.settings.return_to
        elif k in (UP, DOWN):
            order = (0, 1, 3, 4, 2)
            pos = order.index(self.settings.index)
            self.settings.index = order[(pos + (1 if k == DOWN else -1)) % len(order)]
        elif k in (LEFT, RIGHT):
            self.settings.adjust(k == RIGHT)

    def reset_chord(self):
        if self.lock_timer:
            self.lock_timer.cancel()
        self.lock_timer = None
        self.lock_candidate.clear()
        self.swallowed.clear()
        # Ignore keys already down at lock, reconnect or event resync.
        self.chord_armed = not self.held
        self.chord_complete = False

    def at_unlock_level(self):
        return (
            self.connected
            and self.volume is not None
            and self.volume[0] == UNLOCK_LEVEL
        )

    def locked_key(self, k, pressed):
        if pressed:
            if self.assistant and self.assistant.active and k in (BACK, UNDO):
                self.assistant.cancel()
                self.paint()
            self.held.add(k)
            if (
                self.chord_complete
                or k not in UNLOCK_KEYS
                or not self.at_unlock_level()
            ):
                self.reset_chord()
            elif self.chord_armed and self.held == UNLOCK_KEYS:
                self.chord_complete = True
        else:
            self.held.discard(k)
            if not self.chord_complete:
                self.reset_chord()

    def speech(self, status, partial="", *, final=""):
        if self.song_input:
            if self.mode != "locked" and self.song is not None:
                self.song_status = status
                self.song = (spotify.song_request(final, explicit=True) or "") if final else partial
                if final:
                    self.song_status = ""
                self.paint()
            return
        self.listening = status in ("Listening…", "Finishing…")
        if self.mode == "test":
            return super().speech(status, partial, final=final)
        self.status = status
        self.live = partial
        if final:
            t = self.t
            t.insert(
                (" " if t.cursor and "".join(t.draft)[t.cursor - 1] != " " else "")
                + " ".join(final.split())
            )
        elif status not in ("Hold TALK to speak", "Listening…", "Finishing…"):
            self.t.note = status
        self.paint()

    def schedule(self, coro):
        task = asyncio.create_task(coro)
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)
        return task

    def open_terminal(self):
        self.mode = "terminal"
        if self.agent < 2:
            self.last_agent = self.agent
        if not self.t.open and not self.t.launching:
            self.schedule(self.server.start(self.t)).add_done_callback(
                lambda _: self.terminal_refresh.set()
            )
        else:
            self.terminal_refresh.set()

    def quick_menu(self):
        if self.voice.pending or not self.connected or self.t.pending:
            return
        if self.mode == "menu":
            self.mode = self.menu_origin
        elif self.mode in ("terminal", "type", "scroll", "morse", "home"):
            if self.mode == "home":
                self.open_terminal()
            self.menu_origin = "morse" if self.mode == "morse" else "terminal"
            self.mode = "menu"
            self.choice = 0
            self.t.offset = 0
        self.paint()

    def cancel_hold(self):
        if self.back_timer:
            self.back_timer.cancel()
            self.back_timer = None

    def toggle_morse(self):
        self.cancel_hold()
        if (
            self.voice.pending
            or self.t.pending
            or not self.connected
            or self.focus_settings
        ):
            return
        if self.mode == "morse":
            self.morse.commit(self.send_live)
            self.morse.reset()
            self.t.offset = 0
            self.mode = "terminal"
        elif self.mode in ("terminal", "home", "menu", "type"):
            self.open_terminal()
            self.morse = morse.Morse()
            self.t.offset = 0
            self.mode = "morse"
        self.paint()

    def send_live(self, char=None, *, key=None):
        # Deliver live keys in order, separate from any unsent TALK draft.
        t = self.t

        async def deliver():
            async with t.direct_lock:
                previous_note = t.note
                try:
                    if not t.open:
                        t.note = "Wait for terminal"
                        return
                    if char:
                        ok = await self.server.literal(t, char)
                        if ok:
                            t.typed(char)
                    else:
                        ok = await self.server.send(t, key)
                        if ok and key in ("Enter", "Escape", "C-c"):
                            t.direct_words.clear()
                            t.native = False
                        elif ok and key in ("BSpace", "C-w"):
                            t.erased(key == "C-w")
                    t.note = "" if ok else "Check terminal"
                except (OSError, TimeoutError):
                    t.note = "Terminal unavailable"
                finally:
                    if self.t is t:
                        self.terminal_refresh.set()
                        if t.note or previous_note or self.mode == "morse":
                            self.paint()

        self.schedule(deliver())

    def morse_key(self, k):
        m = self.morse
        if m.chart:
            if k in (UP, DOWN):
                m.numbers = not m.numbers
            return
        if k == LEFT:
            if self.t.open:
                m.change(self.send_live, True)
            else:
                self.open_terminal()
                self.mode = "morse"
        elif m.start is not None:
            return
        elif k == RIGHT:
            m.right_start = time.monotonic()
        elif k == TALK:
            m.talk_start = time.monotonic()
        elif k == ENTER:
            if m.code:
                m.commit(self.send_live)
            elif self.t.open:
                self.send_live(key="Enter")
        elif k in (UP, DOWN):
            if self.t.selecting:
                self.send_live(key="Up" if k == UP else "Down")
            else:
                self.scroll(1 if k == UP else -1)
        elif k == UNDO:
            if m.code:
                m.back()
            elif self.t.direct_words:
                self.send_live(key="C-w")
            else:
                self.quick_menu()

    def release_morse(self, k):
        m = self.morse
        if k == LEFT:
            m.change(self.send_live, False)
        elif k == RIGHT and m.right_start is not None:
            if time.monotonic() - m.right_start >= 0.45:
                m.upper = not m.upper
            elif m.commit(self.send_live):
                self.send_live(" ")
            m.right_start = None
        elif k == TALK and m.talk_start is not None:
            if not m.chart and time.monotonic() - m.talk_start < 0.45:
                if m.code:
                    m.back()
                else:
                    self.send_live(key="BSpace")
            m.chart = False
            m.talk_start = None
        self.paint()

    def write(self, key=None, text=None, submit=False):
        t = self.t
        if not t.open:
            t.note = "Opening terminal · wait for prompt"
            self.open_terminal()
            return
        if t.pending:
            return
        t.pending = True
        t.note = ""

        async def send():
            try:
                if await self.server.send(t, key, text):
                    if key in ("Escape", "Enter", "C-c"):
                        t.native = False
                        t.direct_words.clear()
                    elif text and not key:
                        for ch in text:
                            t.typed(ch)
                    elif key == "BSpace":
                        t.erased()
                    if submit:
                        t.clear()
                else:
                    t.note = "Input failed · check the terminal"
            except (TimeoutError, OSError):
                t.note = "Terminal did not respond"
            finally:
                t.pending = False
                self.terminal_refresh.set()
                self.paint()

        self.schedule(send())

    def choose(self):
        action = view.menu_items(self.agent)[self.choice][1]
        self.mode = self.menu_origin
        if action == "type":
            self.page = self.pos = 0
            self.mode = "type"
        elif action == "morse":
            self.mode = "terminal"
            self.toggle_morse()
        elif action == "switch":
            self.agent = self.last_agent if self.agent == 2 else 2
            self.open_terminal()
        elif action == "native":
            self.t.native = not self.t.native
        elif action == "settings":
            self.mode = "menu"
            self.open_settings()
        elif action == "/":
            if self.t.draft and self.mode != "morse":
                self.toggle_morse()
            self.send_live("/")
        elif action.startswith("/"):
            if self.t.draft and self.mode != "morse":
                self.toggle_morse()
            self.write("Enter", action)
        elif action == "clear":
            self.t.clear()
            self.t.note = ""
        elif action == "paste":
            if self.t.draft:
                self.write(text="".join(self.t.draft), submit=True)
        else:
            self.write(action)

    def scroll(self, direction):
        if self.t.mouse:
            self.send_live(key="WheelUp" if direction > 0 else "WheelDown")
        elif self.t.alternate:
            self.send_live(key="PageUp" if direction > 0 else "PageDown")
        else:
            self.t.offset = min(
                self.t.history_size, max(0, self.t.offset + direction * 5)
            )
            if self.mode != "morse":
                self.mode = "scroll" if self.t.offset else "terminal"
            self.terminal_refresh.set()

    def type_key(self, k):
        if k == BACK:
            self.mode = "terminal"
        elif k == TALK:
            self.page = (self.page + 1) % len(view.KEYBOARDS)
        elif k == ENTER:
            char = view.KEYBOARDS[self.page][self.pos]
            if char == "✓":
                self.mode = "terminal"
            elif char == "⌫":
                self.t.erase()
            elif char == "◀":
                self.t.cursor = max(0, self.t.cursor - 1)
            elif char == "▶":
                self.t.cursor = min(len("".join(self.t.draft)), self.t.cursor + 1)
            else:
                self.t.insert(char)
        else:
            self.pos = move(k, self.pos, 10, 4)

    def draft_song(self, query):
        self.activity()
        if self.music.web and self.music.process and self.music.process.autoplay:
            self.music.process.close_view()
        self.pause_game()
        self.cancel_hold()
        self.song = query
        self.song_status = ""
        self.paint()

    def record_song(self):
        self.draft_song("")
        self.song_status = "Listening…"
        self.song_input = True
        self.voice.press()

    def song_key(self, k):
        if k == BACK:
            self.song = None
        elif k == UNDO:
            self.song = " ".join(self.song.split()[:-1])
        elif k == TALK:
            self.record_song()
        elif k == ENTER and self.song:
            self.search_song(self.song)
            return
        self.paint()

    def search_song(self, query, *, autoplay=False):
        if self.mode == "locked" or self.settings.locked or not self.music.web_enabled:
            return False
        self.activity()
        self.pause_game()
        self.cancel_hold()
        if self.music.airplay:
            cleanup = self.music.stop()
            if cleanup:
                self.schedule(cleanup)
            self.music.airplay = False
        self.app = 1
        self.mode = "spotify"
        self.music.start()
        web = self.music.process
        if not web:
            self.song = query
            self.song_status = "Player unavailable"
            self.paint()
            return False
        self.song = None
        web.search(query, autoplay=autoplay)
        self.paint()
        return True

    def app_key(self, k):
        if self.mode == "apps":
            if k == BACK:
                self.mode = "test"
            elif k in (LEFT, RIGHT):
                self.app = (self.app + (1 if k == RIGHT else -1)) % len(view.APP_NAMES)
            elif k in (UP, DOWN):
                if self.app < 3:
                    self.main_app = self.app
                    self.app = 3 if k == DOWN else 4
                else:
                    self.app = self.main_app
            elif k == ENTER:
                if self.app == 4:
                    self.open_settings()
                elif self.app == 5:
                    self.mode = "jobs"
                    self.jobs.detail = False
                    self.jobs.due = 0
                    self.refresh_jobs()
                else:
                    self.mode = ("home", "spotify", "games", "posthog")[self.app]
                    if self.mode == "spotify":
                        self.music.start()
                    elif self.mode == "posthog":
                        self.dashboard.select(0, self.schedule, self.paint)
        elif self.mode == "spotify":
            music = self.music
            if k == TALK and music.web_enabled:
                self.record_song()
            elif music.web and music.process and music.process.browsing:
                web = music.process
                if k == BACK:
                    web.close_view()
                    music.due = 0
                elif web.query or web.wait_results:
                    return
                elif web.large and k in DIRECTIONS:
                    self.schedule(web.key(self,{UP:"Up",DOWN:"Down",LEFT:"Left",RIGHT:"Right"}[k]))
                elif web.large and k == ENTER:
                    self.schedule(web.key(self,"Return"))
                elif k == UNDO:
                    self.schedule(web.key(self,"F7"))
                elif k == ENTER and web.frame and not web.fault:
                    self.schedule(web.refresh(self, click=True))
                elif k in DIRECTIONS:
                    web.steer(*DIRECTIONS[k])
            elif music.web and music.process and (k == UP or (k == ENTER and not music.track.title and not music.error)):
                music.process.browsing = True
                music.process.next_frame = 0
            elif k in (BACK, UNDO):
                if k == UNDO or not music.track.title:
                    cleanup = music.stop()
                    if cleanup:
                        self.schedule(cleanup)
                self.mode = "apps"
            elif (k in (UP, DOWN) and (not music.track.title or music.error or music.web_enabled)) or (
                k == ENTER and (not music.process or music.error)
            ):
                cleanup = music.stop()
                if cleanup:
                    self.schedule(cleanup)
                if k in (UP, DOWN):
                    music.airplay = not music.airplay
                music.start()
            elif k in (ENTER, LEFT, RIGHT) and music.track.title and music.track.controls:
                action = {LEFT: "Previous", RIGHT: "Next", ENTER: "PlayPause"}[k]
                self.schedule(music.update(music.process, action, self.paint))
        elif self.mode == "posthog":
            self.posthog_key(k)
        elif self.mode == "jobs":
            page = self.jobs
            if k == BACK:
                if page.detail:
                    page.detail = False
                else:
                    self.mode = "apps"
            elif k in (UP, DOWN):
                page.move(1 if k == DOWN else -1)
            elif k in (LEFT, RIGHT):
                page.switch(1 if k == RIGHT else -1)
            elif k == ENTER and page.rows:
                page.detail = True
                page.offset = 0
                page.due = 0
                self.refresh_jobs()
        elif self.mode == "games":
            if k == BACK:
                self.mode = "apps"
            elif k in (LEFT, RIGHT, UP, DOWN):
                self.game = 1 - self.game
            elif k == ENTER:
                self.mode = "pairs" if self.game else "dash"
                self.round = games.Pairs() if self.game else games.DaisyDash()
        elif k == BACK:
            self.round = None
            self.mode = "games"
        elif k == ENTER:
            self.round.enter(time.monotonic())
        elif k in (UP, DOWN, LEFT, RIGHT):
            if self.mode == "pairs":
                self.round.pos = move(k, self.round.pos, 4, 3)
            else:
                self.round.turn(((k == RIGHT) - (k == LEFT), (k == DOWN) - (k == UP)),
                                time.monotonic())

    def refresh_jobs(self):
        page = self.jobs
        if not page.ready():
            return
        page.busy = True

        async def poll():
            try:
                page.update(await asyncio.to_thread(jobs.inventory))
            finally:
                page.busy = False
                page.due = time.monotonic() + 15
                if self.mode == "jobs" and not self.idle:
                    self.paint()

        self.schedule(poll())

    def posthog_key(self, k):
        dashboard = self.dashboard
        if k == BACK:
            if dashboard.adding and dashboard.folders:
                dashboard.select(0, self.schedule, self.paint)
            else:
                dashboard.close()
                self.mode = "apps"
        elif dashboard.adding:
            if dashboard.job and not dashboard.job.done():
                return
            if k in (LEFT, RIGHT):
                dashboard.region = 1 - dashboard.region
            elif k == ENTER:
                dashboard.job = self.schedule(dashboard.link(self.paint))
        elif k == UNDO:
            dashboard.close()
            dashboard.adding = True
        elif k in (LEFT, RIGHT, ENTER):
            dashboard.select((k == RIGHT) - (k == LEFT), self.schedule, self.paint)

    def pause_game(self):
        if self.mode == "dash":
            self.round.pause()

    def flush_candidate(self):
        if self.lock_timer:
            self.lock_timer.cancel()
        self.lock_timer = None
        pending, self.lock_candidate = self.lock_candidate, {}
        for code in pending.values():
            self.dispatch(code, 1)

    def key(self, code, value):
        if code not in KEYS or value not in (0, 1):
            return
        k = KEYS[code]
        if k in self.swallowed:
            if not value:
                self.swallowed.remove(k)
                self.held.discard(k)
            return
        if self.mode == "locked":
            self.dispatch(code, value)
            return
        # Only reserve these keys at the configured level. An ordinary tap
        # is delivered on release or timeout, whichever comes first.
        if value and (k in self.held or k in self.lock_candidate):
            return
        if value and not self.held and k in UNLOCK_KEYS and self.at_unlock_level():
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                pass
            else:
                self.lock_candidate[k] = code
                if self.lock_candidate.keys() == UNLOCK_KEYS:
                    self.held.update(UNLOCK_KEYS)
                    self.reset_chord()
                    self.lock()
                    self.paint()
                elif not self.lock_timer:
                    self.lock_timer = loop.call_later(0.135, self.flush_candidate)
                return
        if self.lock_candidate:
            self.flush_candidate()
            # A short tap can wake the clock during this very release.
            # Consume that release now so the next tap still works.
            if not value and k in self.swallowed:
                self.swallowed.remove(k)
                self.held.discard(k)
                return
        self.dispatch(code, value)

    def dispatch(self, code, value):
        if code not in KEYS or value not in (0, 1):
            return
        k = KEYS[code]
        if (k in self.held) == bool(value):
            return
        if self.mode == "locked":
            self.locked_key(k, value)
            return
        if value:
            was_idle = self.idle
            if was_idle and not (self.assistant and self.assistant.active) and self.idle_music_key(k):
                return
            self.activity()
            if self.assistant and self.assistant.active:
                self.swallowed.add(k)
                if k in (BACK, UNDO):
                    self.assistant.cancel()
                elif k in (UP, DOWN):
                    self.assistant.offset = max(0, self.assistant.offset + (4 if k == DOWN else -4))
                self.paint()
                return
            if was_idle:
                self.swallowed.add(k)
                self.paint()
                return
        if not value:
            self.held.discard(k)
            if k == BACK and self.back_timer:
                self.cancel_hold()
                if (
                    self.mode in ("terminal", "morse")
                    and self.t.selecting
                    and (self.mode == "morse" or not self.t.draft)
                ):
                    # Dismiss exactly the visible CLI menu. Do not leave the
                    # terminal or insert a pending Morse character on Escape.
                    if self.mode == "morse":
                        self.morse.reset()
                    self.send_live(key="Escape")
                elif self.mode == "morse":
                    self.toggle_morse()
                elif self.mode == "type":
                    self.mode = "terminal"
                elif self.mode == "home":
                    self.mode = "apps"
                elif self.mode == "terminal":
                    self.mode = "home"
                self.paint()
                return
            if self.mode == "morse" and k in (LEFT, RIGHT, TALK):
                self.release_morse(k)
                return
            if k == TALK and self.voice.pending:
                self.voice.release()
            if self.mode == "test":
                self.paint()
            return
        self.held.add(k)
        self.seen.add(k)
        self.last = k
        self.cancel_hold()
        if self.voice.pending:
            if k == UNDO:
                self.voice.release(cancel=True)
                self.speech("Dictation cancelled")
            return
        if self.song is not None:
            self.song_key(k)
            return
        if self.mode in ("apps", "spotify", "games", "dash", "pairs", "posthog", "jobs"):
            self.app_key(k)
            self.paint()
            return
        if self.mode == "settings":
            self.settings_key(k)
            if self.assistant and not self.settings.wake:
                self.assistant.cancel()
            self.paint()
            return
        if self.mode == "home" and self.focus_settings and k == BACK:
            self.focus_settings = False
            self.paint()
            return
        if k == BACK and self.mode == "morse" and self.morse.chart:
            self.morse.chart = False
            self.morse.talk_start = None
            self.paint()
            return
        if k == BACK and self.mode in ("home", "terminal", "type", "morse"):
            if not self.t.pending and self.morse.start is None:
                self.back_timer = asyncio.get_running_loop().call_later(
                    HOLD_BACK, self.toggle_morse
                )
            return
        if self.mode == "home":
            if k in (UP, DOWN):
                pos = len(PROJECTS) if self.focus_settings else self.i
                pos = (pos + (1 if k == DOWN else -1)) % (len(PROJECTS) + 1)
                self.focus_settings = pos == len(PROJECTS)
                if not self.focus_settings:
                    self.i = pos
            elif self.focus_settings:
                if k == ENTER:
                    self.open_settings()
            elif k in (LEFT, RIGHT):
                self.agent = (self.agent + (1 if k == RIGHT else -1)) % 3
            elif k in (ENTER, TALK, UNDO):
                self.open_terminal()
                if k == TALK:
                    self.voice.press()
                if k == UNDO:
                    self.quick_menu()
        elif self.mode == "test":
            if k == BACK:
                self.replay.stop()
                self.mode = "apps"
            elif k == ENTER:
                self.replay.toggle(self.paint)
            elif k == LEFT:
                self.replay.clear()
                self.status = "Recording cleared"
            elif k == TALK:
                self.voice.press()
            elif k == UP:
                self.offset += 4
            elif k == DOWN:
                self.offset -= 4
            elif k == UNDO:
                self.status = (
                    "Last word removed" if pop_word(self.history) else "Nothing to undo"
                )
                self.offset = 0
        elif self.t.pending:
            return
        elif self.mode == "morse":
            self.morse_key(k)
        elif k == UNDO and self.mode in ("terminal", "type"):
            if self.t.draft:
                self.t.erase(word=True)
            else:
                self.quick_menu()
        elif self.mode == "type":
            self.type_key(k)
        elif self.mode == "menu":
            if k in (BACK, UNDO):
                self.mode = self.menu_origin
            elif k == ENTER:
                self.choose()
            else:
                self.choice = move(k, self.choice, 4, 4)
        elif self.mode == "scroll":
            if k in (UP, DOWN):
                self.scroll(1 if k == UP else -1)
            else:
                self.t.offset = 0
                self.mode = "terminal"
                self.terminal_refresh.set()
            return
        elif self.mode == "terminal":
            t = self.t
            if k == TALK:
                t.note = ""
                self.voice.press()
            elif k == ENTER:
                if not t.open:
                    self.open_terminal()
                elif t.draft:
                    self.write("Enter", "".join(t.draft), True)
                else:
                    self.write("Enter")
            elif t.draft:
                if k == RIGHT:
                    self.page = self.pos = 0
                    self.mode = "type"
                elif k == LEFT:
                    self.quick_menu()
                else:
                    t.cursor = min(
                        len("".join(t.draft)),
                        max(0, t.cursor + (-45 if k == UP else 45)),
                    )
            elif k in (UP, DOWN) and not t.selecting:
                self.scroll(1 if k == UP else -1)
                return
            else:
                self.send_live(
                    key={UP: "Up", DOWN: "Down", LEFT: "Left", RIGHT: "Right"}[k]
                )
                return
        self.paint()


def move(k, pos, w, h):
    y, x = divmod(pos, w)
    return ((y + (k == DOWN) - (k == UP)) % h) * w + (
        x + (k == RIGHT) - (k == LEFT)
    ) % w


DIRECTIONS = {LEFT: (-1, 0), RIGHT: (1, 0), UP: (0, -1), DOWN: (0, 1)}


async def tick(s):
    minute = time.strftime("%H:%M")
    last = None
    fast_until = 0
    while True:
        # Wake immediately after tmux accepts input. Poll briefly for delayed
        # CLI redraws, keeping one reader and the old idle polling interval.
        delay = 0.04 if s.mode in ("morse", "dash", "pairs") else 0.11
        if s.mode == "spotify" and s.music.web and s.music.process and s.music.process.browsing:
            delay = 0.04
        if time.monotonic() < fast_until:
            delay = 0.018
        try:
            async with asyncio.timeout(delay):
                await s.terminal_refresh.wait()
        except TimeoutError:
            pass
        else:
            s.terminal_refresh.clear()
            fast_until = time.monotonic() + 0.14
        if s.assistant:
            s.assistant.sync()
        s.update_idle()
        if s.mode in ("dash", "pairs") and not (s.assistant and s.assistant.active) and s.round.tick(time.monotonic()):
            s.paint()
        s.poll_music()
        if s.mode == "jobs" and not s.idle:
            s.refresh_jobs()
        if (s.mode == "spotify" and not s.idle and s.song is None and s.music.web and s.music.process
                and s.music.process.browsing and not (s.assistant and s.assistant.active)):
            web = s.music.process
            web.update_cursor({DIRECTIONS[k] for k in s.held if k in DIRECTIONS})
            if not web.busy and time.monotonic() >= web.next_frame:
                s.schedule(web.refresh(s))
        if s.popup_until and time.monotonic() >= s.popup_until:
            s.popup_until = 0
            s.paint()
        if s.mode == "morse" and s.morse.advance(s.send_live, time.monotonic()):
            s.paint()
        if s.mode == "test" and s.replay.playing:
            s.paint()
        now = time.strftime("%H:%M")
        if (s.idle or s.mode in ("apps", "home", "locked")) and minute != now:
            s.paint()
        minute = now
        if s.idle or s.mode not in ("terminal", "scroll", "morse"):
            continue
        t = s.t
        try:
            changed = await s.server.read(t)
        except (TimeoutError, OSError):
            t.note = "Waiting for terminal"
            changed = True
        key = (t.name, t.open, t.launching, t.note, s.mode, t.offset)
        if (
            s.t is t
            and (changed or key != last)
            and s.mode in ("terminal", "scroll", "morse")
        ):
            s.paint()
        last = key


class Voice(talk.Dictation):
    def press(self):
        if not self.pending:
            self.screen.replay.clear()
        super().press()

    async def disconnect(self):
        self.screen.replay.clear()
        await super().disconnect()
        await self.screen.replay.drain()

    def release(self, cancel=False):
        super().release(cancel)
        if self.pending and self.screen.listening and not cancel:
            self.screen.speech("Finishing…", self.screen.live)

    async def streaming(self, target):
        stream = None
        clip = bytearray()
        timer = None
        loop = asyncio.get_running_loop()
        try:
            if self.finish.is_set():
                return
            self.proc = await asyncio.create_subprocess_exec(
                "pw-record",
                "--raw",
                "--format",
                "s16",
                "--rate",
                "16000",
                "--channels",
                "1",
                "--latency",
                "20ms",
                "--target",
                target,
                "-P",
                "{ node.dont-reconnect = true }",
                "-",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
                limit=4 * 1024 * 1024,
            )
            if self.finish.is_set():
                return
            timer = loop.call_later(talk.MAX_SECONDS, self.release)
            self.screen.speech("Listening…")
            decoder = (
                speech.Utterance
                if hasattr(self.model, "create_stream")
                else speech.VoskUtterance
            )
            stream = await asyncio.to_thread(decoder, self.model)
            previous = ""
            while not self.cancelled:
                try:
                    block = await asyncio.wait_for(
                        self.proc.stdout.readexactly(3200), 2.5
                    )
                except asyncio.IncompleteReadError as ex:
                    block = ex.partial
                if block and not self.cancelled:
                    if len(clip) + len(block) > talk.MAX_SECONDS * replay.BYTES_PER_SEC:
                        self.release()
                        break
                    clip.extend(block)
                    text = await asyncio.to_thread(stream.add, block)
                    if text != previous and not self.cancelled:
                        self.screen.speech(
                            "Finishing…" if self.finish.is_set() else "Listening…", text
                        )
                        previous = text
                if len(block) < 3200:
                    break
            if self.cancelled:
                return
            if not self.finish.is_set():
                raise RuntimeError("Pico disconnected")
            words = await asyncio.to_thread(stream.finish)
            if self.cancelled:
                return
            if clip:
                self.screen.replay.save(clip)
            if words:
                self.screen.speech("Hold TALK to speak", final=words)
                log.info("Voice draft · %d words", len(words.split()))
            else:
                self.screen.speech("No speech · Hold TALK")
        except Exception as error:  # noqa: BLE001 - a speech backend failure must not take down active chats.
            if not self.cancelled:
                self.screen.speech("Check the Pico mic · try again")
            log.warning("Voice error · %s", type(error).__name__)
        finally:
            if timer:
                timer.cancel()
            if self.proc and self.proc.returncode is None:
                with suppress(ProcessLookupError):
                    self.proc.terminate()
                try:
                    await asyncio.wait_for(self.proc.communicate(), 1)
                except TimeoutError:
                    with suppress(ProcessLookupError):
                        self.proc.kill()
                    await self.proc.wait()
            self.proc = None
            if stream is not None:
                stream.close()

    async def record(self):
        try:
            if self.screen.assistant:
                await self.screen.assistant.pause()
            await self.screen.replay.drain()
            target = getattr(self, "target", None) or await replay.pico_node()
            if self.cancelled:
                return
            if not target:
                self.screen.speech("Check the Pico mic")
                return
            await self.streaming(target)
        except OSError:
            self.screen.speech("Check the Pico mic")
        finally:
            self.pending = False
            self.screen.song_input = False
            if self.screen.song is not None:
                self.screen.paint()


async def refresh(s):
    before = None
    checked = 0
    while True:
        stamps = []
        for p in (
            Path.home() / ".codex/auth.json",
            Path.home() / ".claude/.credentials.json",
        ):
            try:
                stamps.append(p.stat().st_mtime_ns)
            except OSError:
                stamps.append(0)
        if stamps != before or time.monotonic() - checked > 300:
            checked = time.monotonic()
            before = stamps
            old = s.ready
            s.ready = list(await asyncio.gather(engine.status(0), engine.status(1)))
            if old != s.ready:
                s.paint()
                log.info("Agent sign-ins · Codex %s · Claude %s", *s.ready)
        await asyncio.sleep(4)


async def read_keys(s):
    while True:
        dev = find_pico()
        if not dev:
            await asyncio.sleep(0.6)
            continue
        try:
            dev.grab()
            s.voice.target = await replay.pico_node()
            s.connected = True
            s.held = {KEYS[c] for c in dev.active_keys() if c in KEYS}
            s.reset_chord()
            s.paint()
            log.info("Pico connected and ready")
            syncing = False
            async for event in dev.async_read_loop():
                if event.type == ev.EV_SYN and event.code == ev.SYN_DROPPED:
                    syncing = True
                    s.connected = False
                    if s.assistant:
                        s.assistant.cancel()
                    s.pause_game()
                    s.reset_chord()
                    s.cancel_hold()
                    s.morse = morse.Morse()
                    await s.voice.disconnect()
                elif syncing:
                    if event.type == ev.EV_SYN and event.code == ev.SYN_REPORT:
                        syncing = False
                        s.connected = True
                        s.held = {KEYS[c] for c in dev.active_keys() if c in KEYS}
                        s.reset_chord()
                        s.speech("Hold TALK to speak")
                elif event.type == ev.EV_KEY:
                    s.key(event.code, event.value)
        except OSError as ex:
            if ex.errno not in (errno.ENODEV, errno.ENXIO, errno.EIO):
                raise
        finally:
            dev.close()
            s.connected = False
            if s.assistant:
                s.assistant.cancel()
            s.pause_game()
            s.dial_update(None)
            s.cancel_hold()
            s.morse = morse.Morse()
            await s.voice.disconnect()
            s.held.clear()
            s.reset_chord()
            s.speech("Hold TALK to speak")


async def main():
    talk.SetLogLevel(-1)
    s = Desk()
    try:
        model = await asyncio.to_thread(speech.load, [label for _, label in PROJECTS[1:]])
        log.info("Moonshine Medium Streaming English ready")
    except Exception as exc:  # noqa: BLE001 - optional native decoder can fail at import or load.
        log.warning("Using Vosk fallback · %s", type(exc).__name__)
        model = await asyncio.to_thread(talk.Model, str(talk.MODEL))
    s.voice = Voice(model, s)
    s.assistant = handsfree.Assistant(s)
    jobs = []
    try:
        s.open()
        jobs = [
            asyncio.create_task(run(s))
            for run in (refresh, tick, read_keys, dial.monitor)
        ]
        await asyncio.gather(*jobs)
    finally:
        cleanup = s.music.stop()
        if cleanup:
            await cleanup
        jobs.extend(s.tasks)
        for job in jobs:
            job.cancel()
        await asyncio.gather(*jobs, return_exceptions=True)
        await s.assistant.pause()
        await s.voice.disconnect()
        await s.server.stop()
        s.restore()


async def run():
    task = asyncio.create_task(main())
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, task.cancel)
    with suppress(asyncio.CancelledError):
        await task


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    asyncio.run(run())
