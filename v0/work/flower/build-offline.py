from pathlib import Path
import gzip, hashlib, io, json, os, struct, subprocess

here = Path(__file__).resolve().parent
rescue = Path("/tmp/mona-panel-assets")
start = (rescue / "build/start").read_bytes()
base_archive = gzip.decompress((rescue / "out/ramfs.gz").read_bytes())
assert subprocess.run(["tar","-xOf","-","sbin/start"],input=base_archive,capture_output=True,check=True).stdout == start
commands = []
words = iter(json.loads((here/"tft35a-init.json").read_text()))
params = []
for w in words:
    if w > 255:
        if params:
            commands.append("echo '" + " ".join(params) + "' > \"$lcd_command\" || return 1")
            params = []
        if w >> 24 == 1: params = [f"{w & 255:02x}"]
        elif w >> 24 == 2: commands.append("sleep 1")
        else: raise ValueError(w)
    else: params.append(f"{w:02x}")
if params: commands.append("echo '" + " ".join(params) + "' > \"$lcd_command\" || return 1")

extra = b"""
# Keep the known working bars visible briefly, then leave the flower on the panel.
if [ "$(cat /run/lcd-result 2>/dev/null)" != bars-written ]; then exit 1; fi
sleep 6
mkdir -p /sys/kernel/debug
mount -t debugfs none /sys/kernel/debug 2>/dev/null || :
lcd_command=/sys/kernel/debug/dri/spi35.0/command
apply_panel_setup() {
""" + ("\n".join(commands)).encode() + b"""
}
if [ -w "$lcd_command" ]; then apply_panel_setup || echo 'Vendor init unavailable'; fi
for display in /sys/class/graphics/fb[0-9]*; do
    [ "$(cat "$display/name")" = ili9486drmfb ] || continue
    printf '\\033[?25l' > /dev/tty1
    /usr/local/bin/write-flower "/dev/${display##*/}" /flower.rgb565 || exit 1
    echo flower-written >/run/lcd-result
    /sbin/test-log flower
    break
done
"""
delayed_log = b"(sleep 20; /sbin/test-log final) &"
assert start.rstrip().endswith(delayed_log)
patched = start.rstrip().removesuffix(delayed_log) + extra
subprocess.run(["/bin/sh","-n"],input=patched,check=True)
frame=(here/"cosmos.rgb565").read_bytes()
assert hashlib.sha256(frame).hexdigest() == "e44f2efc82c770f7cc420d3327cf8392b8637fdb6140cff9c8719101ec5dc864"
items = [("sbin/start",0o100755,patched),("usr/local/bin/write-flower",0o100755,(here/"write-flower").read_bytes()),("flower.rgb565",0o100644,frame),("TRAILER!!!",0,b"")]
out=io.BytesIO()
for inode,(name,mode,content) in enumerate(items,1):
    n=name.encode()+b"\0"
    fields=[inode,mode,0,0,1,0,len(content),0,0,0,0,len(n),0]
    out.write(b"070701"+"".join(f"{w:08x}" for w in fields).encode()+n)
    out.write(b"\0"*(-out.tell()%4));out.write(content);out.write(b"\0"*(-out.tell()%4))
out.write(b"\0"*(-out.tell()%512))
raw=out.getvalue()
for name,_,content in items[:-1]:
    got=subprocess.run(["tar","-xOf","-",name],input=raw,capture_output=True,check=True).stdout
    assert got==content,name
(here/"flower.cpio.gz").write_bytes(gzip.compress(raw,mtime=0))
cfg=(rescue/"build/cruzer-test.cfg").read_text()
base=cfg[cfg.index("menuentry"):cfg.index('menuentry "UP 7000 - Alpine Linux"')]
entry=base.replace("offline LCD test","offline flower").replace("initrd /up7000-lcd-test/ramfs.gz","initrd /up7000-lcd-test/ramfs.gz /up7000-lcd-test/flower.cpio.gz")
(here/"flower-grub.cfg").write_text(cfg.replace(base,entry+base,1))
print("Checked the original rescue program, flower image, startup script and boot archive.")
