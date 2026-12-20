"""Receive audio from an iPhone over AirPlay or directly via Spotify Connect."""

import asyncio
import os
import re
import secrets
import subprocess
import threading
import time
import unicodedata
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

import web_player

APPS = Path.home() / ".local/share/mona-apps"
BIN = APPS / "spotifyd"
AIR = APPS / "airplay/usr"
AIR_BIN = AIR / "bin/shairport-sync"
CONFIG = Path.home() / ".config/mona-desk/airplay.conf"
PLAYER = "org.mpris.MediaPlayer2.Player"
PROPS = "org.freedesktop.DBus.Properties"


def song_request(words, explicit=False, play_only=False):
    """Recognise music searches. Only direct play requests can skip the picker."""
    words = " ".join(words.split()).strip(" ,.!?…-")
    # Streaming speech can include the end of the trigger, discourse markers
    # or punctuation between the verb and title.
    words = re.sub(
        r"^(?:(?:(?:hey[, ]+)?mona|hey|okay|ok|um|uh|please|hi|so|ah)\b[ ,.!?…:-]*)+",
        "",
        words,
        flags=re.IGNORECASE,
    )
    match = re.fullmatch(
        r"(?:(?:(?:can|could|would|will) (?:you|we)|i(?:'d|’d| would) like (?:you )?to|i want (?:you )?to|please|just|spotify)\b[ ,.!?…:-]*)*"
        r"(play|shuffle|put on|queue|request|listen to|find (?:the |a )?song|search spotify for)\b[ ,.!?…:-]+(.+)",
        words,
        re.IGNORECASE,
    )
    if match:
        if play_only and match[1].lower() not in ("play", "shuffle", "put on", "listen to"):
            return None
        query = match[2]
    elif play_only:
        return None
    elif explicit or re.fullmatch(
        r"(?!what\b|how\b|is\b|who\b|when\b|why\b|where\b|tell\b|show\b|do\b).{1,78} on spotify",
        words,
        re.IGNORECASE,
    ):
        query = words
    else:
        # A clipped first word can leave only "title by artist".
        if not re.fullmatch(
            r"(?:[\w'’-]+ ){1,7}by [\w'’ .&-]{1,44}", words, re.IGNORECASE
        ):
            return None
        if re.match(
            r"(?:who|why|when|where|what|is|can|how|are|does|was|did|show|tell|do|will|read|check|list|find|sort|group|give|set|remind)\b",
            words,
            re.IGNORECASE,
        ):
            return None
        query = re.sub(
            r"^(?:lay|hey|played|playing|plays)\s+", "", words, flags=re.IGNORECASE
        )
    query = re.sub(
        r"^(?:(?:me|the song|the track|(?:(?:some )?(?:music|songs)|a song|some song) (?:by|from)|on spotify)\b[\s,:-]*)+",
        "",
        query,
        flags=re.IGNORECASE,
    )
    query = re.sub(
        r"(?: on spotify| on shuffle| for me|,? please)+$", "", query, flags=re.IGNORECASE
    )
    # Strip a conversational prefix only for unqualified searches.
    if not re.search(r"\s+by\s+", query, re.I):
        query = re.sub(r"^some\s+(?=\S+\s+\S+)", "", query, flags=re.I)
    query = query.replace('"', "").replace("“", "").replace("”", "").strip(" ,.!?…-")
    query = re.sub(
        r"\b(?:[A-Z][ .-]+){2,}[A-Z]\b", lambda m: re.sub(r"[^A-Z]", "", m[0]), query
    )
    if not explicit and re.search(
        r"^(?:(?:a |the )?game\b|daisy dash\b|pairs\b|back\b|the last (?:clip|recording)|chess\b|video\b)",
        query,
        re.IGNORECASE,
    ):
        return None
    return query.strip(" ,.!?")[:110] or None


def matches_request(query, track, *, artist_only=False):
    """Confirm playback against the local media session, including co-credits."""
    def norm(text):
        return "".join(c for c in unicodedata.normalize("NFKD", text.lower())
                       if c.isalnum())

    if not track.playing or not track.title:
        return False
    title, artist = norm(track.title), norm(track.artist)
    parts = re.split(r"\s+by\s+", query, flags=re.I)
    if len(parts) > 1:
        wanted = norm(" by ".join(parts[:-1]))
        who = norm(parts[-1])
        return bool(wanted and who and wanted in title and who in artist)
    wanted = norm(query)
    credits = {norm(a) for a in re.split(r",\s+|\s+(?:&|feat\.?|ft\.?)\s+", track.artist, flags=re.I)}
    if artist_only:
        return bool(wanted and (wanted == artist or wanted in credits))
    return bool(wanted and (wanted in title or wanted in credits or
                            wanted in (artist, title + artist)))


def airplay_config(path):
    """Keep the speaker password on Mona, out of argv and the project terminals."""
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not path.exists():
        pin = secrets.randbelow(9000) + 1000
        with open(
            path, "x", opener=lambda name, flags: os.open(name, flags, 0o600)
        ) as f:
            f.write(
                'general = { name = "Mona"; output_backend = "pa"; mdns_backend = "avahi";'
                ' dbus_service_bus = "session"; mpris_service_bus = "session";'
                f' password = "{pin}"; }};\n'
                'pa = { application_name = "Mona AirPlay"; };\n'
                'metadata = { enabled = "yes"; include_cover_art = "no";'
                ' cover_art_cache_directory = "";'
                f' pipe_name = "{path.with_suffix(".pipe")}"; }};\n'
            )
    match = re.search(r'password\s*=\s*"(\d{4})"', path.read_text())
    if not match:
        raise ValueError("Missing AirPlay passcode")
    return match[1]


@dataclass(frozen=True)
class Track:
    title: str = ""
    artist: str = ""
    playing: bool = False
    position: int = 0
    duration: int = 0
    connected: bool = False
    controls: bool = True


def airplay_seconds(progress, frame, rate):
    """AirPlay timestamps count audio frames and wrap at 2**32."""
    start, reported, end = map(int, progress.split("/"))
    current = int(frame.split("/")[0]) if frame else reported
    length = (end - start) % (1 << 32)
    offset = (current - start) % (1 << 32)
    # The first sample after a skip may still belong to the previous song.
    if offset > length:
        offset = (reported - start) % (1 << 32)
    if rate <= 0 or offset > length:
        raise ValueError("Invalid AirPlay progress")
    return offset // rate


def player(pid, action, airplay=False, browser=False):
    import dbus

    bus = None
    try:
        bus = dbus.SessionBus(private=True)
        suffix = "ShairportSync" if airplay else f"spotifyd.instance{pid}"
        if browser:
            if not pid or pid != web_player.browser_pid():
                return Track()
            suffix = f"chromium.instance{pid}"
        name = "org.mpris.MediaPlayer2." + suffix
        if not bus.name_has_owner(name):
            return Track()
        # Pin the unique bus owner before sending controls, even across restarts.
        owner = bus.get_name_owner(name)
        daemon = bus.get_object(
            "org.freedesktop.DBus", "/org/freedesktop/DBus", introspect=False
        )
        if (
            daemon.GetConnectionUnixProcessID(
                owner, dbus_interface="org.freedesktop.DBus", timeout=2
            )
            != pid
        ):
            raise OSError("Another receiver owns the media controls")
        obj = bus.get_object(owner, "/org/mpris/MediaPlayer2", introspect=False)
        controls = True
        if airplay:
            service = "org.gnome.ShairportSync"
            receiver = bus.get_object(
                owner, "/org/gnome/ShairportSync", introspect=False
            )
            get = receiver.get_dbus_method("Get", PROPS)
            if not get(service, "Active", timeout=2):
                return Track()
            controls = bool(get(service + ".RemoteControl", "Available", timeout=2))
        if action and controls:
            obj.get_dbus_method(action, PLAYER)(timeout=2)
        props = obj.GetAll(PLAYER, dbus_interface=PROPS, timeout=2)
        data = props.get("Metadata", {})
        position = max(0, int(props.get("Position", 0)) // 1000000)
        if airplay and data.get("mpris:length"):
            # Shairport's MPRIS Position stays at zero. Use the actual audio
            # clock, so pausing, buffering and seeking do not run a fake timer.
            with suppress(dbus.DBusException, ValueError, TypeError):
                frame = get(service, "FramePosition", timeout=2)
                if not frame:
                    receiver.get_dbus_method("SetFramePositionUpdateInterval", service)(
                        0.5, timeout=2
                    )
                position = airplay_seconds(
                    get(service + ".RemoteControl", "ProgressString", timeout=2),
                    frame,
                    int(get(service, "OutputRate", timeout=2)),
                )
        return Track(
            str(data.get("xesam:title") or ("iPhone audio" if airplay else ""))[:180],
            ", ".join(data.get("xesam:artist", []))[:180],
            props.get("PlaybackStatus") == "Playing",
            position,
            max(0, int(data.get("mpris:length", 0)) // 1000000),
            True,
            controls,
        )
    except dbus.DBusException as exc:
        raise OSError("Media controls unavailable") from exc
    finally:
        if bus is not None:
            bus.close()


class Music:
    def __init__(self):
        self.process = None
        self.track = Track()
        self.web_enabled = web_player.enabled()
        self.airplay = AIR_BIN.is_file() and not self.web_enabled
        self.pin = self.error = self.problem = ""
        self.due = 0
        self.lock = asyncio.Lock()

    @property
    def web(self):
        return self.web_enabled and not self.airplay

    def source(self):
        # The dedicated browser can outlive Desk and play behind other apps.
        pid = (
            web_player.browser_pid() if self.web else getattr(self.process, "pid", None)
        )
        return pid, self.airplay, self.web

    async def interrupt(self):
        """Pause a playing source, keeping a receipt for this wake only."""
        async with self.lock:
            pid, air, web = self.source()
            if not pid:
                return
            with suppress(OSError, ImportError, ValueError, TypeError):
                before = await asyncio.to_thread(player, pid, None, air, web)
                if (
                    before.playing
                    and before.controls
                    and self.source() == (pid, air, web)
                ):
                    await asyncio.to_thread(player, pid, "Pause", air, web)
                    self.due = 0
                    return pid, air, web, before

    async def confirm_request(self, proc, query, active, *, artist_only=False):
        """Wait for actual Spotify playback. A sent key alone proves nothing."""
        pid = proc.pid
        deadline = time.monotonic() + 6
        while pid and active() and time.monotonic() < deadline:
            async with self.lock:
                if not active() or self.process is not proc or self.source() != (pid, False, True):
                    return False
                with suppress(OSError, ImportError, ValueError, TypeError):
                    current = await asyncio.to_thread(player, pid, None, False, True)
                    if active() and matches_request(query, current, artist_only=artist_only):
                        self.track = current
                        self.due = 0
                        return True
            await asyncio.sleep(0.2)
        return False

    async def restore(self, receipt):
        if not receipt:
            return
        pid, air, web, before = receipt
        async with self.lock:
            if self.source() != (pid, air, web):
                return
            with suppress(OSError, ImportError, ValueError, TypeError):
                now = await asyncio.to_thread(player, pid, None, air, web)
                if (
                    now.connected
                    and now.controls
                    and not now.playing
                    and (now.title, now.artist) == (before.title, before.artist)
                    and self.source() == (pid, air, web)
                ):
                    await asyncio.to_thread(player, pid, "Play", air, web)
                    self.due = 0

    def start(self):
        if self.process and self.process.poll() is None:
            return
        self.track = Track()
        self.process = None
        self.pin = self.error = self.problem = ""
        self.due = 0
        try:
            env = os.environ.copy()
            if self.airplay:
                self.pin = airplay_config(CONFIG)
                args = [str(AIR_BIN), "-c", str(CONFIG)]
                env["LD_LIBRARY_PATH"] = str(AIR / "lib/aarch64-linux-gnu")
            elif self.web:
                self.process = web_player.Browser()
                return
            else:
                args = [
                    str(BIN),
                    "--no-daemon",
                    "--device-name",
                    "Mona",
                    "--backend",
                    "pulseaudio",
                    "--use-mpris",
                    "--no-audio-cache",
                    "--initial-volume",
                    "45",
                ]
            self.process = subprocess.Popen(
                args,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
            threading.Thread(
                target=self.monitor, args=(self.process,), daemon=True
            ).start()
        except (OSError, ValueError):
            self.error = (
                "Check AirPlay setup" if self.airplay else "Check spotifyd setup"
            )
            if self.web:
                self.error = "Check the web player"

    def monitor(self, proc):
        # Discard raw logs, retaining only a short, non-identifying failure reason.
        with proc.stdout as lines:
            for raw in lines:
                if self.process is not proc:
                    break
                line = raw.lower()
                if b"audio key error" in line:
                    self.problem = "Spotify rejected the stream"
                elif b"premium" in line and b"required" in line:
                    self.problem = "Spotify Premium required"
                elif b"failed to open" in line and b"audio" in line:
                    self.problem = "Check speaker connection"
                elif b"skipping" in line and not self.problem:
                    self.problem = "Spotify skipped this track"

    def stop(self):
        proc, self.process = self.process, None
        self.track = Track()
        self.pin = ""
        if isinstance(proc, web_player.Browser):
            proc.close_view()
            return self.pause_web(proc)
        if proc and proc.poll() is None:
            with suppress(ProcessLookupError):
                proc.terminate()
            return self.reap(proc)

    @staticmethod
    async def pause_web(proc):
        with suppress(OSError, ImportError, ValueError, TypeError):
            await asyncio.to_thread(player, proc.pid, "Pause", False, True)

    @staticmethod
    async def reap(proc):
        try:
            await asyncio.to_thread(proc.wait, 3)
        except subprocess.TimeoutExpired:
            proc.kill()
            await asyncio.to_thread(proc.wait)

    async def update(self, proc, action, repaint):
        async with self.lock:
            if self.process is not proc or (proc is None and not self.web):
                return
            if proc and proc.poll() is not None:
                self.process = None
                self.error = self.problem or "Receiver stopped"
                self.track = Track()
                repaint()
                return
            # The clock can observe an existing signed-in player before
            # Spotify has been opened in Desk. Never launch one on idle.
            pid, air, web = self.source()
            try:
                track = (
                    await asyncio.to_thread(player, pid, action, air, web)
                    if pid
                    else Track()
                )
                if track.playing:
                    self.problem = ""
                error = self.problem
            except (OSError, ImportError, ValueError, TypeError):
                track, error = self.track, "Can’t reach media controls"
            if self.process is proc and self.source() == (pid, air, web):
                changed = (self.track, self.error) != (track, error)
                self.track, self.error = track, error
                self.due = time.monotonic() + (0.25 if action else 1)
                if changed:
                    repaint()
