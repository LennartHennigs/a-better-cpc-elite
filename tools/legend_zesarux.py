#!/usr/bin/env python3
"""Run the unpacked Elite Legend 128K image in ZEsarUX (headless) and talk to it over ZRCP, to read its memory.

usage: python3 -I tools/legend_zesarux.py DUMPDIR OUTDIR [KEYS ...]
  DUMPDIR  the output of tools/legend_unpack.py (mem48.bin, bank0-7.bin; use a path without spaces, ZRCP does not quote)
  OUTDIR   where ram.bin (all 128 KB of RAM, bank n at n*16384), screen.png and state.zsf are written
  KEYS     optional extra keys typed after the title, e.g. 2 5 (buy menu, then the carrier market)
Needs ZEsarUX in ~/.local/bin (scripts/install-zesarux.sh). It starts its own emulator on port 10000 and stops it at the end.
Boot: machine 128K, the dump written into RAM through ZRCP (zone 0), SP=&5FFF, PC=&793C (the game's start, which the disk loader jumps to), N at "Load New Commander",
Space at the title. The TR-DOS loader is not run. Third-party data stays in work/; nothing is copied into the repo.
"""
import os, socket, struct, subprocess, sys, time, zlib

ZX = os.path.expanduser("~/.local/bin/zesarux")

class Z:
    def __init__(s, port=10000):
        for _ in range(40):
            try: s.s = socket.create_connection(("127.0.0.1", port), timeout=10); break
            except OSError: time.sleep(0.25)
        else: raise SystemExit("ZEsarUX did not start")
        s.s.settimeout(0.5); s.read(0.5)
    def read(s, wait=0.3):
        time.sleep(wait); out = b""
        try:
            while True:
                x = s.s.recv(65536)
                if not x: break
                out += x; time.sleep(0.05)
        except Exception: pass
        return out.decode(errors="replace")
    def cmd(s, c, wait=0.4):
        s.s.sendall((c + "\n").encode()); return s.read(wait).replace("command> ", "").strip()
    def tap(s, k, t=0.25):
        s.cmd(f"send-keys-event {k} 1", 0.05); time.sleep(t); s.cmd(f"send-keys-event {k} 0", 0.05); time.sleep(0.4)

def bmp2png(src, dst):
    d = open(src, "rb").read(); off = struct.unpack("<I", d[10:14])[0]; w, h = struct.unpack("<ii", d[18:26])
    assert struct.unpack("<H", d[28:30])[0] == 24
    row = (w * 3 + 3) // 4 * 4; rows = []
    for y in range(abs(h)):
        r = d[off + y * row: off + y * row + w * 3]; px = bytearray()
        for x in range(w): px += bytes((r[x * 3 + 2], r[x * 3 + 1], r[x * 3]))
        rows.append(b"\0" + bytes(px))
    if h > 0: rows.reverse()
    def ch(t, b): return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xffffffff)
    open(dst, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, abs(h), 8, 2, 0, 0, 0)) + ch(b"IDAT", zlib.compress(b"".join(rows))) + ch(b"IEND", b""))

def main():
    dump, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); keys = sys.argv[3:]
    os.makedirs(out, exist_ok=True)
    p = subprocess.Popen([ZX, "--noconfigfile", "--vo", "null", "--ao", "null", "--nosplash", "--machine", "128k", "--noautoload", "--enable-remoteprotocol"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    try:
        z = Z(); time.sleep(1)
        m = open(dump + "/mem48.bin", "rb").read()           # &4000-&BFFF = banks 5 and 2
        open(out + "/b5.bin", "wb").write(m[:0x4000]); open(out + "/b2.bin", "wb").write(m[0x4000:])
        z.cmd("set-memory-zone 0")
        for n, f in ((5, out + "/b5.bin"), (2, out + "/b2.bin"), *[(i, f"{dump}/bank{i}.bin") for i in (0, 1, 3, 4, 6, 7)]):
            z.cmd(f"load-binary {f} {n * 0x4000} 0")
        z.cmd("set-memory-zone -1")
        z.cmd("set-register SP=5FFFH"); z.cmd("set-register PC=793CH"); time.sleep(3)
        z.cmd("send-keys-string 300 N", 1); time.sleep(3)
        z.tap(128); time.sleep(4)                               # Space: docked
        for k in keys: z.cmd(f"send-keys-string 300 {k}", 1); time.sleep(2.5)
        z.cmd(f"save-screen {out}/screen.bmp", 0.8); bmp2png(out + "/screen.bmp", out + "/screen.png"); os.remove(out + "/screen.bmp")
        z.cmd("set-memory-zone 0"); z.cmd(f"save-binary {out}/ram.bin 0 131072", 2); z.cmd("set-memory-zone -1")
        z.cmd(f"snapshot-save {out}/state.zsf", 1)
        print("wrote", out + "/ram.bin, screen.png, state.zsf")
    finally:
        p.terminate()

if __name__ == "__main__":
    main()
