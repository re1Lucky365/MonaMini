"""Local browser display for the physical keypad. No remote browser interface."""

import asyncio
import os
import subprocess
import time
from pathlib import Path

from PIL import Image, ImageDraw

PROFILE = Path.home() / ".config/mona-web"
RUNTIME = Path(os.getenv("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")) / "mona-player"
AUTH = RUNTIME / "auth"
SERVICE = "mona-web-player.service"
WIDTH, HEIGHT = 1080, 720


# Six colours of the extension's existing ready indicator. Only the
# first two represent a new search result. The others belong to an artist.
SIGNALS = {
    (38, 113, 83): True,
    (36, 82, 146): "artist",
    (114, 74, 144): "start",
    (171, 84, 35): "off",
    (161, 44, 103): "smart",
    (23, 152, 135): "shuffled",
}


def enabled():
    return (PROFILE / ".desk-enabled").is_file()


def browser_pid():
    """Accept only Chromium running as this user with the dedicated profile."""
    try:
        pid = int(os.readlink(PROFILE / "SingletonLock").rsplit("-", 1)[1])
        proc = Path("/proc") / str(pid)
        if (
            proc.stat().st_uid != os.getuid()
            or (proc / "exe").resolve().name != "chromium"
        ):
            return None
        args = (proc / "cmdline").read_bytes().replace(b"\0", b" ").split()
        if os.fsencode(f"--user-data-dir={PROFILE}") in args:
            return pid
    except (ValueError, OSError, IndexError):
        pass
    return None


class Browser:
    """Reuse the signed-in player. A cold start uses a local X display."""

    def __init__(self):
        self.pid = browser_pid()
        self.until = time.monotonic() + 18
        self.launch = None
        self.frame = None
        self.browsing = self.zoom = self.large = False
        self.keys = asyncio.Lock()
        self.query = ""
        self.deadline = 0
        self.wait_results = 0
        self.autoplay = ""
        self.previous_page = None
        self.generation = 0
        self.x, self.y = WIDTH // 2, HEIGHT // 2
        self.direction = (0, 0)
        self.repeat = self.next_frame = 0
        self.busy = False
        self.fault = False
        if not self.pid:
            self.launch = subprocess.Popen(
                ["systemctl", "--user", "start", "--no-block", SERVICE],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

    def poll(self):
        if self.launch and self.launch.poll() not in (0, None):
            return 1
        self.pid = browser_pid()
        return None if self.pid or time.monotonic() < self.until else 1

    def close_view(self):
        self.generation += 1
        self.autoplay = ""
        self.previous_page = None
        self.direction = (0, 0)
        self.browsing = False
        self.query = ""
        self.wait_results = 0
        self.frame = None

    def search(self, query, *, autoplay=False):
        self.close_view()
        self.browsing = True
        self.query = query
        self.autoplay = query if autoplay else ""
        self.deadline = time.monotonic() + 17
        self.next_frame = 0

    def move(self, dx, dy, step=15):
        self.x = max(1, min(WIDTH - 2, self.x + dx * step))
        self.y = max(1, min(HEIGHT - 2, self.y + dy * step))

    def steer(self, dx, dy):
        self.direction = (dx, dy)
        self.move(dx, dy, 8 if self.zoom else 16)
        self.repeat = time.monotonic() + 0.32
        self.next_frame = 0

    def update_cursor(self, held):
        if self.direction not in held:
            self.direction = (0, 0)
        elif time.monotonic() >= self.repeat:
            self.move(*self.direction, step=16 if self.zoom else 36)
            self.repeat = time.monotonic() + 0.055
            self.next_frame = 0

    def display(self):
        # Only Desk's private X display is visible. No page contents are saved.
        from Xlib import display

        if not self.pid or self.pid != browser_pid() or not AUTH.is_file():
            raise OSError("No player")
        if os.environ.get("XAUTHORITY") != str(AUTH):
            raise OSError("Wrong local display")
        d = display.Display(":77")
        try:
            screen = d.screen()
            if (screen.width_in_pixels, screen.height_in_pixels, screen.root_depth) != (
                WIDTH,
                HEIGHT,
                24,
            ):
                raise OSError("Wrong dimensions")
            return d
        except BaseException:
            d.close()
            raise

    @staticmethod
    def marker(root):
        from Xlib import X

        strip = root.get_image(0, 0, 20, 144, X.ZPixmap, 0xFFFFFFFF)
        image = Image.frombytes("RGB", (20, 144), strip.data, "raw", "BGRX")
        for y in range(143):
            for x in range(16):
                if image.getpixel((x, y)) == (244, 127, 189) and image.getpixel(
                    (x + 3, y + 1)
                ) == (244, 127, 189):
                    return x, y
        return None

    def keyboard(self, code, query):
        from Xlib import XK, X
        from Xlib.ext import xtest

        d = self.display()
        try:
            marker = self.marker(d.screen().root)
            if code != "F7" and not marker:
                return False
            if code in ("F2", "F4", "F9"):
                # X keycodes are layout dependent. Encode the Unicode draft
                # in hex so punctuation cannot become a browser shortcut.
                clean = query.strip()[:110].encode("utf8").hex()
                if not clean:
                    return False
                codes = [code, *clean, "Return"]
            else:
                codes = [code]
            for name in codes:
                n = d.keysym_to_keycode(XK.string_to_keysym(name))
                if not n:
                    return False
                xtest.fake_input(d, X.KeyPress, n)
                xtest.fake_input(d, X.KeyRelease, n)
            d.sync()
            return True
        finally:
            d.close()

    async def key(self, screen, code, generation=None, *, artist=False):
        async with self.keys:
            if (
                not self.browsing
                or screen.mode != "spotify"
                or screen.music.process is not self
                or (generation is not None and self.generation != generation)
            ):
                return
            try:
                current = self.generation
                query = self.query
                if code == "F4":
                    if (
                        not self.autoplay
                        or screen.settings.locked
                        or screen.song is not None
                    ):
                        return
                    # Consume the request before the first event. Never retry
                    # a Play click, even if the browser disappears mid-request.
                    query, self.autoplay = self.autoplay, ""
                # F9 can only open a matching artist page. F4 can only play a song.
                command = "F9" if code == "F4" and artist else code
                ok = await asyncio.to_thread(self.keyboard, command, query)
                if current != self.generation:
                    return
                if code == "F2" and ok:
                    self.query = ""
                    self.frame = None
                    self.wait_results = time.monotonic() + 10
                    self.next_frame = time.monotonic() + 0.3
                else:
                    self.next_frame = 0
                if code == "F4":
                    def active():
                        return (current == self.generation and self.browsing
                                and screen.mode == "spotify" and not screen.settings.locked
                                and screen.music.process is self and screen.song is None)

                    if ok and artist:
                        ok = await self.finish_artist(active)
                    played = ok and await screen.music.confirm_request(
                        self, query, active, artist_only=artist
                    )
                    if not active():
                        return
                    self.close_view()
                    if not played:
                        screen.draft_song(query)
                        screen.song_status = "Couldn’t start playback · Enter to choose"
                    screen.paint()
                if code in ("Return", "F4"):
                    screen.music.due = 0
            except Exception:  # noqa: BLE001 - X11 can close during a key event
                self.fault = True

    async def finish_artist(self, active):
        """Start an artist context and require ordinary shuffle, even on a cold player."""
        deadline = time.monotonic() + 10
        sent = set()
        while active() and time.monotonic() < deadline:
            await asyncio.sleep(0.12)
            _, state = await asyncio.to_thread(self.playback_marker)
            if not active():
                break
            if state == "shuffled":
                return True
            if state in ("start", "off", "smart") and state not in sent:
                if state == "start":
                    # A new Spotify context can reset the previous shuffle setting.
                    sent.difference_update(("off", "smart"))
                sent.add(state)
                if not await asyncio.to_thread(self.keyboard, "F8", ""):
                    break
        return False

    def playback_marker(self):
        """Read only the extension's page token and ready flag, never the player view."""
        from Xlib import X

        d = self.display()
        try:
            root = d.screen().root
            marker = self.marker(root)
            if marker is None:
                return None, False
            left, top = marker
            strip = root.get_image(left, top + 2, 20, 1, X.ZPixmap, 0xFFFFFFFF)
            image = Image.frombytes("RGB", (20, 1), strip.data, "raw", "BGRX")
            return image.getpixel((10, 0)), SIGNALS.get(image.getpixel((18, 0)), False)
        finally:
            d.close()

    async def play_locked(self, screen, query):
        """A single spoken request. Keep browsing, drafts and UI navigation disabled."""
        generation = self.generation

        def active():
            return (
                screen.mode == "locked"
                and screen.settings.locked
                and screen.music.web
                and screen.music.process is self
                and not self.browsing
                and self.generation == generation
                and screen.assistant is not None
                and screen.assistant.restricted is True
                and screen.assistant.locked_spotify
                and screen.assistant.eligible()
            )

        if not query.strip() or not active():
            return False
        async with self.keys:
            try:
                previous = None
                deadline = time.monotonic() + 17
                while active() and time.monotonic() < deadline:
                    if self.poll() is not None:
                        return False
                    if self.pid:
                        page, ready = await asyncio.to_thread(self.playback_marker)
                        if not active():
                            return False
                        if previous is None and page is not None:
                            if not await asyncio.to_thread(self.keyboard, "F2", query):
                                return False
                            previous = page
                            deadline = time.monotonic() + 10
                        elif page is not None and page != previous and ready in (True, "artist"):
                            # The extension also verifies the title and artist against
                            # this exact query before activating a single matching row.
                            command = "F9" if ready == "artist" else "F4"
                            sent = await asyncio.to_thread(self.keyboard, command, query)
                            if sent and ready == "artist":
                                sent = await self.finish_artist(active)
                            return sent and await screen.music.confirm_request(
                                self, query, active, artist_only=ready == "artist"
                            )
                    await asyncio.sleep(0.15)
            except Exception:  # noqa: BLE001 - X11 drivers can fail during a player restart
                return False
        return False

    def picture(self, x, y, zoom, click):
        from Xlib import X
        from Xlib.ext import xtest

        d = self.display()
        try:
            root = d.screen().root
            marker = self.marker(root)
            if marker:
                left, top = marker
                w, h = WIDTH - left, HEIGHT - top
                buf = root.get_image(left, top, w, h, X.ZPixmap, 0xFFFFFFFF)
                img = Image.frombytes("RGB", (w, h), buf.data, "raw", "BGRX")
                page = img.getpixel((10, 2))
                ready = SIGNALS.get(img.getpixel((18, 2)), False)
                img.paste("#fff7e9", (0, 0, 24, 8))
                frame = img.resize((480, 320), Image.Resampling.LANCZOS)
                frame.info.update(page=page, playable=ready)
                return frame
            if click:
                xtest.fake_input(d, X.MotionNotify, root=root, x=x, y=y)
                xtest.fake_input(d, X.ButtonPress, 1)
                xtest.fake_input(d, X.ButtonRelease, 1)
            d.sync()
            w, h = (480, 284) if zoom else (WIDTH, HEIGHT)
            left = min(max(0, x - w // 2), WIDTH - w)
            top = min(max(0, y - h // 2), HEIGHT - h)
            buf = root.get_image(left, top, w, h, X.ZPixmap, 0xFFFFFFFF)
            img = Image.frombytes("RGB", (w, h), buf.data, "raw", "BGRX")
        finally:
            d.close()
        if not zoom:
            img = img.resize((426, 284), Image.Resampling.BILINEAR)
        cx, cy = round((x - left) * img.width / w), round((y - top) * img.height / h)
        pen = ImageDraw.Draw(img)
        pen.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), outline="#322335", width=3)
        pen.ellipse((cx - 5, cy - 5, cx + 5, cy + 5), outline="#ff9cc8", width=2)
        pen.point((cx, cy), "white")
        return img

    async def refresh(self, screen, click=False):
        if (
            not self.browsing
            or screen.mode != "spotify"
            or screen.music.process is not self
        ):
            return
        if not click and (self.busy or time.monotonic() < self.next_frame):
            return
        self.busy = True
        generation = self.generation
        x, y, zoom = self.x, self.y, self.zoom
        try:
            frame = await asyncio.to_thread(self.picture, x, y, zoom, click)
            if (
                self.browsing
                and self.generation == generation
                and screen.mode == "spotify"
                and screen.music.process is self
                and (x, y, zoom) == (self.x, self.y, self.zoom)
            ):
                self.large = frame.size == (480, 320)
                if self.wait_results and not self.query:
                    elapsed = 10 - (self.wait_results - time.monotonic())
                    if self.autoplay and elapsed < 10:
                        page = frame.info.get("page")
                        if (
                            not page
                            or self.previous_page == page
                            or frame.info.get("playable") not in (True, "artist")
                        ):
                            return
                        await self.key(screen, "F4", generation, artist=frame.info["playable"] == "artist")
                        return
                    self.autoplay = ""
                    # Suppress the previous page and the temporary empty state
                    # until the large-print selection is actually present.
                    selected = self.large and any(
                        n > 3000 and rgb == (255, 198, 205)
                        for n, rgb in frame.getcolors(20000) or ()
                    )
                    if elapsed < 10 and (elapsed < 1 or not selected):
                        return
                    self.wait_results = 0
                if self.query:
                    if time.monotonic() > self.deadline:
                        query = self.query
                        self.close_view()
                        screen.draft_song(query)
                        screen.song_status = "Player not ready · try again"
                        screen.paint()
                        return
                    if self.large:
                        self.previous_page = frame.info.get("page")
                        await self.key(screen, "F2", generation)
                        return
                self.frame = frame
                self.fault = False
                screen.paint()
        except Exception:  # noqa: BLE001 - optional X driver may fail at import or while running
            self.fault = True
            screen.paint()
        finally:
            self.next_frame = time.monotonic() + 0.14
            self.busy = False
