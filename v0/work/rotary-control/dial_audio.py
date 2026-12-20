"""Apply rotary events in Mona's PipeWire user session."""
import socket
import struct
import subprocess
import sys

ADDRESS = "\0mona-pico-dial-v1"
SINK = "@DEFAULT_AUDIO_SINK@"
COMMANDS = {
    1: ("set-volume", "--limit", "1.0", SINK, "5%+"),
    2: ("set-volume", SINK, "5%-"),
    3: ("set-mute", SINK, "toggle"),
}


def apply(action):
    try:
        subprocess.run(["wpctl", *COMMANDS[action]], timeout=2, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"Volume adjustment failed: {exc}", file=sys.stderr, flush=True)


def main():
    cred_size = struct.calcsize("3i")
    with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_PASSCRED, 1)
        listener.bind(ADDRESS)
        while True:
            data, meta, flags, _ = listener.recvmsg(8, socket.CMSG_SPACE(cred_size))
            if flags or len(data) != 1 or data[0] not in COMMANDS:
                continue
            for level, kind, creds in meta:
                if level == socket.SOL_SOCKET and kind == socket.SCM_CREDENTIALS:
                    _, uid, _ = struct.unpack("3i", creds)
                    if uid == 0:  # The system keypad bridge owns the serial port.
                        apply(data[0])
                    break


if __name__ == "__main__":
    main()
