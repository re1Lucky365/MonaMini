#!/usr/bin/env python3
"""Hold Mona's TALK switch to dictate to the LCD using local speech recognition."""
import asyncio
import errno
import fcntl
import json
import logging
import os
import signal
from collections import deque
from contextlib import suppress
from pathlib import Path

from evdev import ecodes as ev
from PIL import Image, ImageChops, ImageDraw, ImageFont
from vosk import KaldiRecognizer, Model, SetLogLevel

from key_test import KEYS, NAMES, SIZE, display, find_pico, lcd_path

ROOT = Path(__file__).resolve().parent
MODEL = ROOT / 'vosk-model-small-en-us-0.15'
DEFAULT_MIC = 'alsa_input.usb-C-Media_Electronics_Inc._USB_PnP_Sound_Device-00.analog-mono'
TALK = ev.KEY_4
MAX_SECONDS = 90
log = logging.getLogger('mona-talk')


def wrap(draw, text, font, width):
    lines = ['']
    for word in text.split():
        proposed = (lines[-1] + ' ' + word).strip()
        if draw.textlength(proposed,font=font) > width and lines[-1]:
            lines.append(word)
        else:
            lines[-1] = proposed
    return lines


class Screen:
    def __init__(self):
        self.fb = None
        self.previous = None
        self.history = deque(maxlen=24)
        self.live = ''
        self.status = 'Hold TALK to speak'
        self.offset = 0
        self.held = set()
        self.seen = set()
        self.last = None
        self.connected = False
        self.carry = None
        self.title = ImageFont.load_default(size=27)
        self.body = ImageFont.load_default(size=23)
        self.label = ImageFont.load_default(size=18)
        self.small = ImageFont.load_default(size=15)

    def open(self):
        self.fb = lcd_path().open('r+b', buffering=0)
        self.previous = os.pread(self.fb.fileno(), SIZE, 0)
        with suppress(PermissionError):
            fcntl.ioctl(self.fb, 0x4611, 0)
        # The old full-screen app has no text history. Show its last visible
        # words during the transition, until the user dictates a new phrase.
        runtime = os.environ.get('XDG_RUNTIME_DIR')
        if runtime:
            handover = Path(runtime) / 'mona-talk-handover.json'
            if handover.is_file():
                state = json.loads(handover.read_text())
                self.history.extend(state['history'])
                self.seen.update(state['seen'])
                self.last = state['last']
                handover.unlink()
            carry = Path(runtime) / 'mona-talk-handover.png'
            if carry.is_file():
                try:
                    with Image.open(carry) as im:
                        self.carry = im.convert('RGB')
                finally:
                    carry.unlink(missing_ok=True)
        self.paint()

    def speech(self, status, partial='', *, final=''):
        if final:
            self.history.append(final)
            self.carry = None
        if partial or final:
            self.offset = 0
        self.live = partial
        self.status = status
        self.paint()

    def undo(self):
        if self.history:
            self.history.pop()
            self.status = 'Last phrase removed'
        elif self.carry is not None:
            self.carry = None
            self.status = 'Transcript cleared'
        else:
            self.status = 'Nothing to undo'
        self.offset = 0
        log.info('UNDO: %s', self.status)

    def key(self, code, value):
        index = KEYS[code]
        if value:
            self.seen.add(index)
            self.held.add(index)
            self.last = index
            if code == ev.KEY_2:
                self.offset += 4
            elif code == ev.KEY_6:
                self.offset -= 4
            log.info('Key %d %s | %d/8', index + 1, NAMES[index], len(self.seen))
        else:
            self.held.discard(index)
        self.paint()

    def frame(self):
        cream = '#fff4e4'
        plum = '#513244'
        im = Image.new('RGB', (480, 320), cream)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((10, 8, 469, 47), 10, fill=plum)
        d.text((22, 27), 'Transcript', anchor='lm', font=self.title, fill=cream)
        d.text((456, 27), self.status, anchor='rm', font=self.small, fill='#ffe2bd')
        words = ' '.join((*self.history, self.live)).strip()
        if words:
            lines = wrap(d, words, self.body, 442)
            rows = 5
            self.offset = min(max(self.offset, 0), max(0, len(lines) - rows))
            end = len(lines) - self.offset
            for row, line in enumerate(lines[max(0, end - rows):end]):
                d.text((18, 52 + row * 26), line, font=self.body, fill='#332a31')
            if len(lines) > rows:
                d.text((461, 190), f'UP / DOWN   {end}/{len(lines)}', anchor='rm',
                       font=self.small, fill='#74465a')
        elif self.carry is not None:
            im.paste(self.carry, (18, 54))
        else:
            d.text((18, 60), 'Your words will appear here.', font=self.body, fill='#776572')

        d.line((14, 203, 465, 203), fill='#d8bda8', width=1)
        d.text((16, 217), 'Key test', anchor='lm', font=self.label, fill=plum)
        if self.connected:
            last = '' if self.last is None else f'{NAMES[self.last]}    '
            key_status = f'{last}{len(self.seen)} / 8'
        else:
            key_status = 'Waiting for keypad'
        d.text((463, 217), key_status, anchor='rm', font=self.small, fill=plum)
        for i, name in enumerate(NAMES):
            x = 14 + (i % 4) * 114
            y = 233 + (i // 4) * 42
            if i in self.held:
                fill, ink = '#a33e66', '#ffffff'
            elif i in self.seen:
                fill, ink = '#cde3d0', '#234635'
            else:
                fill, ink = '#f0e0d0', plum
            border = '#a33e66' if i == self.last else fill
            d.rounded_rectangle((x, y, x + 107, y + 35), 7, fill=fill, outline=border, width=2)
            d.text((x + 54, y + 18), name, anchor='mm', font=self.label, fill=ink)
        return im

    def paint(self):
        if self.fb is None:
            return
        r, g, b = self.frame().split()
        hi = ImageChops.add(r.point(HIGH), g.point(GREEN_H))
        lo = ImageChops.add(g.point(GREEN_L), b.point(BLUE))
        out = bytearray(SIZE)
        out[0::2], out[1::2] = lo.tobytes(), hi.tobytes()
        display(self.fb.fileno(), out)

    def restore(self):
        if self.fb:
            try:
                if len(self.previous) == SIZE:
                    display(self.fb.fileno(), self.previous)
            finally:
                self.fb.close()
                self.fb = None


HIGH=[n & 248 for n in range(256)]
GREEN_H=[n >> 5 for n in range(256)]
GREEN_L=[(n & 28) << 3 for n in range(256)]
BLUE=[n >> 3 for n in range(256)]


class Dictation:
    def __init__(self, model, screen):
        self.model = model
        self.screen = screen
        self.task = self.proc = None
        self.finish = None
        self.cancelled = False
        self.pending = False

    def key(self, code, value):
        if code not in KEYS or value not in (0, 1):
            return
        if (KEYS[code] in self.screen.held) == bool(value):
            return
        if code == TALK:
            if value:
                self.press()
            else:
                self.release()
        elif code == ev.KEY_3 and value:
            if self.pending and not self.cancelled:
                self.release(cancel=True)
                self.screen.live = ''
                self.screen.offset = 0
                self.screen.status = 'Dictation cancelled'
                log.info('UNDO: active dictation cancelled')
            else:
                self.screen.undo()
        self.screen.key(code, value)

    def press(self):
        if self.task and not self.task.done():
            return
        self.cancelled = False
        self.pending = True
        self.finish = asyncio.Event()
        self.task = asyncio.create_task(self.record())

    def release(self, cancel=False):
        if self.task and not self.task.done():
            self.cancelled |= cancel
            self.finish.set()
            if self.proc and self.proc.returncode is None:
                with suppress(ProcessLookupError):
                    self.proc.terminate()

    async def record(self):
        stopper = None
        try:
            if self.finish.is_set():
                if not self.cancelled:
                    self.screen.speech('Hold TALK to speak')
                return
            self.proc = await asyncio.create_subprocess_exec(
                'pw-record','--raw','--format','s16','--rate','16000','--channels','1',
                '--latency','20ms','--target',os.getenv('MONA_TALK_SOURCE',DEFAULT_MIC),
                '-P','{ node.dont-reconnect = true }','-',
                stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL)
            if self.finish.is_set():
                self.release(self.cancelled)
            else:
                self.screen.speech('Listening…')
            log.info('Recording started')
            rec = await asyncio.to_thread(KaldiRecognizer,self.model,16000)
            async def limit():
                await asyncio.sleep(MAX_SECONDS)
                self.release()
            stopper = asyncio.create_task(limit())
            done = []
            previous = ''
            total = 0
            while True:
                try:
                    chunk = await asyncio.wait_for(self.proc.stdout.readexactly(3200),2.5)
                except asyncio.IncompleteReadError as ex:
                    chunk = ex.partial
                    eof = True
                else:
                    eof = False
                if chunk and not self.cancelled:
                    total += len(chunk)
                    if await asyncio.to_thread(rec.AcceptWaveform,chunk):
                        segment=json.loads(rec.Result()).get('text','')
                        if segment:
                            done.append(segment)
                        partial=''
                    else:
                        partial=json.loads(rec.PartialResult()).get('partial','')
                    words=' '.join(done+([partial] if partial else []))
                    if words != previous and not self.finish.is_set():
                        self.screen.speech('Listening…', words)
                        previous=words
                if eof:
                    break
            if self.cancelled:
                return
            if not self.finish.is_set():
                raise RuntimeError('capture ended before release')
            last=json.loads(await asyncio.to_thread(rec.FinalResult)).get('text','')
            if self.cancelled:
                return
            self.pending = False
            words=' '.join(done+([last] if last else []))
            if words:
                self.screen.speech('Hold TALK to speak', final=words)
                log.info('Transcript on LCD: %d words (%d audio bytes)',len(words.split()),total)
            else:
                self.screen.speech('No speech · Hold TALK')
                log.info('No words detected (%d audio bytes)',total)
        except (OSError,RuntimeError,asyncio.TimeoutError,ValueError) as ex:
            if not self.cancelled:
                self.screen.speech('Check the USB mic')
                log.warning('Capture or recognition failed (%s)',type(ex).__name__)
        finally:
            self.pending = False
            if stopper:
                stopper.cancel()
            if self.proc:
                if self.proc.returncode is None:
                    with suppress(ProcessLookupError):
                        self.proc.terminate()
                try:
                    await asyncio.wait_for(self.proc.wait(),1)
                except asyncio.TimeoutError:
                    self.proc.kill()
                    await self.proc.wait()
                self.proc=None

    async def disconnect(self):
        self.release(cancel=True)
        if self.task:
            await self.task


async def main():
    SetLogLevel(-1)
    model=await asyncio.to_thread(Model,str(MODEL))
    screen=Screen()
    speech=Dictation(model,screen)
    log.info('English recognizer ready')
    try:
        screen.open()
        while True:
            dev = find_pico()
            if not dev:
                await asyncio.sleep(.6)
                continue
            try:
                # The Linux console also consumes this USB keyboard unless
                # this display holds it. Closing the device releases the grab.
                dev.grab()
                screen.connected = True
                screen.held = {KEYS[c] for c in dev.active_keys() if c in KEYS}
                screen.paint()
                log.info('Transcript and eight-key display ready')
                syncing = False
                async for event in dev.async_read_loop():
                    if event.type == ev.EV_SYN and event.code == ev.SYN_DROPPED:
                        syncing = True
                        await speech.disconnect()
                        continue
                    if syncing:
                        if event.type == ev.EV_SYN and event.code == ev.SYN_REPORT:
                            syncing = False
                            screen.held = {KEYS[c] for c in dev.active_keys() if c in KEYS}
                            screen.speech('Hold TALK to speak')
                        continue
                    if event.type == ev.EV_KEY:
                        speech.key(event.code, event.value)
            except OSError as ex:
                if ex.errno not in (errno.ENODEV, errno.ENXIO, errno.EIO):
                    raise
            finally:
                dev.close()
                await speech.disconnect()
                screen.connected = False
                screen.held.clear()
                screen.speech('Hold TALK to speak')
    finally:
        await speech.disconnect()
        screen.restore()

async def run():
    task=asyncio.create_task(main())
    loop=asyncio.get_running_loop()
    for sig in (signal.SIGTERM,signal.SIGINT):
        loop.add_signal_handler(sig,task.cancel)
    with suppress(asyncio.CancelledError):
        await task

if __name__=='__main__':
    logging.basicConfig(level=logging.INFO,format='%(message)s')
    asyncio.run(run())
