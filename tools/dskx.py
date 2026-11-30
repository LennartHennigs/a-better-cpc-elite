#!/usr/bin/env python3
"""List and extract AMSDOS files from a CPC DSK image (standard or extended). The command line is read-only; add_payload and remove_file edit an image in memory for build_dsk.py and add_files.py.

usage: dskx.py IMAGE.dsk [OUTDIR]
Prints one line per file with the AMSDOS header (load, exec, length); with OUTDIR also
writes each file (header stripped) as NAME and the raw bytes as NAME.raw.
"""
import os
import shutil
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def is_original(path):
    """True for a file in the project root or anywhere under disks/: the original disks, which no tool may write (CLAUDE.md).
    In a worktree `disks` is a symlink into the main checkout, so the guarded places are the resolved ones: the main checkout's root and its disks/ as well."""
    p = Path(path).resolve()
    disks = (ROOT / "disks").resolve()
    return p.parent in (ROOT, disks.parent) or disks in p.parents


def write_atomic(path, data):
    """Write `data` to `path` through a temporary file and os.replace, so a kill or a sync in the middle leaves the old image, not a short one. Keeps the file mode."""
    if is_original(path):
        raise SystemExit(f"dskx: refusing to write {path}: the original disks and the project root are never written (CLAUDE.md)")
    path = Path(path).resolve()
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    if path.exists():
        shutil.copymode(path, tmp)
    os.replace(tmp, path)


def load_sectors(path):
    d = Path(path).read_bytes()
    ext = d[:8] == b"EXTENDED"
    ntracks, nsides = d[0x30], d[0x31]
    sizes = d[0x34:0x34 + ntracks * nsides] if ext else None
    secs, off = {}, 0x100
    for t in range(ntracks * nsides):
        tlen = sizes[t] * 256 if ext else struct.unpack("<H", d[0x32:0x34])[0]
        if tlen == 0:
            continue
        info = d[off:off + 0x100]
        pos = off + 0x100
        for i in range(info[0x15]):
            c, h, r, n = info[0x18 + 8 * i:0x1C + 8 * i]
            actual = struct.unpack("<H", info[0x1E + 8 * i:0x20 + 8 * i])[0] or (128 << n)
            secs[(t, r)] = d[pos:pos + actual]
            pos += actual
        off += tlen
    return secs


def read_files(secs):
    first = min(r for (t, r) in secs if t == 0)
    dirdata = b"".join(secs[(0, first + i)] for i in range(4))
    files = {}
    for i in range(64):
        e = dirdata[i * 32:(i + 1) * 32]
        if e[0] == 0xE5:
            continue
        name = bytes(b & 0x7F for b in e[1:9]).decode("latin1").strip()
        ext = bytes(b & 0x7F for b in e[9:12]).decode("latin1").strip()
        blocks = [b for b in e[16:32] if b]
        files.setdefault((e[0], f"{name}.{ext}"), []).append((e[12], e[15], blocks))
    out = {}
    for key, exts in files.items():
        data = b""
        for _, rc, blocks in sorted(exts):
            for b in blocks:
                for s in (0, 1):
                    ls = b * 2 + s
                    data += secs.get((ls // 9, first + ls % 9), b"\0" * 512)
        # each extent holds rc records of 128 bytes
        out[key] = data[:sum(rc for _, rc, _ in exts) * 128]
    return out

def sector_offsets(d):
    """(track, sector id) -> (file offset in the image bytes, size) for a standard or extended DSK (for writing)."""
    ext = d[:8] == b"EXTENDED"
    ntr = d[0x30] * d[0x31]
    sizes = d[0x34:0x34 + ntr] if ext else None
    out, off = {}, 0x100
    for t in range(ntr):
        tlen = sizes[t] * 256 if ext else struct.unpack("<H", d[0x32:0x34])[0]
        if tlen == 0:
            continue
        info, pos = d[off:off + 0x100], off + 0x100
        for i in range(info[0x15]):
            r, n = info[0x1A + 8 * i], info[0x1B + 8 * i]
            size = struct.unpack("<H", info[0x1E + 8 * i:0x20 + 8 * i])[0] or (128 << n)
            out[(t, r)] = (pos, size)
            pos += size
        off += tlen
    return out


def find_extents(d, secs, first, name):
    """Extents of file `name` (NAME.EXT) in the image bytes `d`: [(extent number, directory entry offset, [block numbers])] in extent order."""
    out = []
    for i in range(64):
        off = secs[(0, first + i // 16)][0] + (i % 16) * 32
        e = d[off:off + 32]
        if e[0] == 0xE5:
            continue
        nm = bytes(x & 0x7F for x in e[1:9]).decode("latin1").strip() + "." + bytes(x & 0x7F for x in e[9:12]).decode("latin1").strip()
        if nm.upper() == name.upper():
            out.append((e[12], off, [x for x in e[16:32] if x]))
    return sorted(out)


def make_header(name, ext, load, length, exe=0):
    """128-byte AMSDOS header of a binary file (user 0, type 2)."""
    h = bytearray(128)
    h[1:9] = name.ljust(8).encode()
    h[9:12] = ext.ljust(3).encode()
    h[18] = 2
    h[21:23] = struct.pack("<H", load)
    h[24:26] = struct.pack("<H", length)
    h[26:28] = struct.pack("<H", exe)
    h[64:67] = struct.pack("<I", length)[:3]
    h[67:69] = struct.pack("<H", sum(h[:67]) & 0xFFFF)
    return bytes(h)


def _entry_name(e):
    """(name, extension) of a directory entry, attribute bits (read-only, System) masked off."""
    return (bytes(b & 0x7F for b in e[1:9]).decode("latin1").strip(), bytes(b & 0x7F for b in e[9:12]).decode("latin1").strip())


def remove_file(d, secs, first, name, ext):
    """Delete a file: mark its directory entries free (0xE5); the blocks are free again, nothing else is touched. Returns the number of entries removed."""
    n = 0
    for i in range(64):
        off = secs[(0, first + i // 16)][0] + (i % 16) * 32
        e = d[off:off + 32]
        if e[0] != 0xE5 and _entry_name(e) == (name, ext):
            d[off] = 0xE5
            n += 1
    return n


def _half_pos(secs, first, ls):
    """Image offset of logical 512-byte half block `ls` (a 1 KB directory block b is halves 2b and 2b+1)."""
    return secs[(ls // 9, first + ls % 9)][0]


def rename_file(d, secs, first, name, ext, new_name, new_ext=None):
    """Rename NAME.EXT in place: every directory entry (the attribute bits, e.g. System, stay) and, when the file starts with a valid AMSDOS header, the name inside it
    with its checksum, so `RUN"NEWNAME` and the header agree. No block moves. new_ext defaults to the old extension. Returns the number of entries renamed (0 = no such file)."""
    new_ext = ext if new_ext is None else new_ext
    if not (1 <= len(new_name) <= 8 and len(new_ext) <= 3):
        raise SystemExit(f"{new_name}.{new_ext}: not an AMSDOS 8.3 name")
    nm, ex = new_name.upper().ljust(8).encode(), new_ext.upper().ljust(3).encode()
    ext0 = find_extents(d, secs, first, f"{name}.{ext}")
    if not ext0:
        return 0
    blk = ext0[0][2][0]                                 # the first block holds the header
    pos = _half_pos(secs, first, blk * 2)
    if amsdos_header(bytes(d[pos:pos + 128])) is not None:
        d[pos + 1:pos + 9], d[pos + 9:pos + 12] = nm, ex
        d[pos + 67:pos + 69] = (sum(d[pos:pos + 67]) & 0xFFFF).to_bytes(2, "little")
    n = 0
    for _, off, _blocks in ext0:
        for k in range(8):
            d[off + 1 + k] = (d[off + 1 + k] & 0x80) | nm[k]
        for k in range(3):
            d[off + 9 + k] = (d[off + 9 + k] & 0x80) | ex[k]
        n += 1
    return n


def add_payload(d, secs, first, name, ext, payload, records):
    """Add a new file whose bytes (header included) are `payload` to the image `d`: free directory entries, free 1 KB blocks, one extent (16 KB = 128 records,
    16 blocks) per 16 KB of the file."""
    entries = [secs[(0, first + i // 16)][0] + (i % 16) * 32 for i in range(64)]
    used, free_entries = {0, 1}, []
    for i, off in enumerate(entries):
        e = d[off:off + 32]
        if e[0] == 0xE5:
            free_entries.append(i)
        else:
            if _entry_name(e) == (name, ext):
                raise SystemExit(f"{name}.{ext} is already on the disk (remove_file first)")
            used.update(x for x in e[16:32] if x)
    nblocks = -(-len(payload) // 1024)
    nextents = -(-nblocks // 16)
    if len(free_entries) < nextents:
        raise SystemExit("no free directory entry")
    blocks = [x for x in range(2, 180) if x not in used][:nblocks]
    if len(blocks) < nblocks:
        raise SystemExit("disk full")
    payload = payload.ljust(nblocks * 1024, b"\xE5")
    for k, blk in enumerate(blocks):
        for half in (0, 1):
            ls = blk * 2 + half
            pos, _size = secs[(ls // 9, first + ls % 9)]
            d[pos:pos + 512] = payload[k * 1024 + half * 512:k * 1024 + half * 512 + 512]
    for x in range(nextents):
        e = bytearray(32)
        e[1:9] = name.ljust(8).encode()
        e[9:12] = ext.ljust(3).encode()
        e[12] = x                                       # extent number
        e[15] = min(128, records - 128 * x)             # records in this extent
        chunk = blocks[x * 16:(x + 1) * 16]
        e[16:16 + len(chunk)] = bytes(chunk)
        d[entries[free_entries[x]]:entries[free_entries[x]] + 32] = e
    return blocks


def add_padded(d, secs, first, name, ext, data, replace=False):
    """add_payload for a finished file (`data` already carries its AMSDOS header, if it has one): the last record is padded with Ctrl-Z. replace=True removes a
    file of the same name first; returns how many directory entries that removed."""
    removed = remove_file(d, secs, first, name, ext) if replace else 0
    records = -(-len(data) // 128)
    add_payload(d, secs, first, name, ext, data.ljust(records * 128, b"\x1a"), records)
    return removed


def amsdos_header(b):
    if len(b) < 128:
        return None
    if sum(b[:67]) & 0xFFFF != struct.unpack("<H", b[67:69])[0]:
        return None
    return dict(type=b[18], load=struct.unpack("<H", b[21:23])[0],
                length=struct.unpack("<H", b[24:26])[0],
                exec=struct.unpack("<H", b[26:28])[0])


def add_file(d, secs, first, name, ext, data, load):
    """Add a new AMSDOS file (header + data); files up to 16 KB (one extent)."""
    payload = make_header(name, ext, load, len(data)) + data
    return add_payload(d, secs, first, name, ext, payload, -(-len(payload) // 128))


def overwrite_file(d, secs, first, name, new, grow=False):
    """Replace the contents of the existing file `name` (NAME.EXT) in the image bytes `d` with `new`, keeping its AMSDOS header and record padding.
    Exits when the header length differs from len(new), unless grow=True: then a longer `new` is accepted as long as it fits the blocks the file already owns (the header
    length and checksum and the record count of the last directory extent are updated). Returns the parsed header."""
    exts = find_extents(d, secs, first, name)
    slots, total = [], 0
    for _, off, blocks in exts:
        total += d[off + 15] * 128
        for b in blocks:
            for s in (0, 1):
                slots.append(_half_pos(secs, first, b * 2 + s))
    hdr = bytearray(d[slots[0]:slots[0] + 128])
    h = amsdos_header(bytes(hdr))
    if h is None:
        raise SystemExit(f"{name}: no AMSDOS header")
    if h["length"] != len(new):
        if not grow:
            raise SystemExit(f"{name}: header length {h['length']} != built length {len(new)}")
        if len(new) < h["length"] or 128 + len(new) > len(slots) * 512:
            raise SystemExit(f"{name}: built length {len(new)} does not fit the {len(slots) * 512 - 128} bytes the file owns (header length {h['length']})")
        records = -(-(128 + len(new)) // 128)
        last = exts[-1][1]
        if d[last + 15] + records - total // 128 > 128:
            raise SystemExit(f"{name}: the last extent cannot take {records - total // 128} more records")
        hdr[24:26] = struct.pack("<H", len(new))
        hdr[64:67] = struct.pack("<I", len(new))[:3]
        hdr[67:69] = struct.pack("<H", sum(hdr[:67]) & 0xFFFF)
        d[last + 15] += records - total // 128
        total = records * 128
        h = amsdos_header(bytes(hdr))
    data = bytes(hdr) + bytes(new)
    data += b"\0" * (total - len(data))
    for k, off in enumerate(slots):
        chunk = data[k * 512:(k + 1) * 512]
        if not chunk:
            break
        d[off:off + len(chunk)] = chunk
    return h


def replace_file(d, secs, first, name, new):
    """Like overwrite_file(grow=True), and when `new` no longer fits the blocks the file owns, the file is removed and added again with fresh blocks (the load and exec addresses of its
    AMSDOS header are kept). Returns the parsed header. The re-added file has no attribute bits (not System/hidden): hide the image again afterwards (tools/hide_files.py)."""
    exts = find_extents(d, secs, first, name)
    pos = _half_pos(secs, first, exts[0][2][0] * 2)
    h = amsdos_header(bytes(d[pos:pos + 128]))
    owned = sum(len(blocks) for _, _, blocks in exts) * 1024
    if h is None or 128 + len(new) <= owned:
        return overwrite_file(d, secs, first, name, new, grow=True)
    nm, ext = name.upper().split(".")
    remove_file(d, secs, first, nm, ext)
    payload = make_header(nm, ext, h["load"], len(new), h["exec"]) + bytes(new)
    add_payload(d, secs, first, nm, ext, payload, -(-len(payload) // 128))
    return dict(h, length=len(new))


if __name__ == "__main__":
    files = read_files(load_sectors(sys.argv[1]))
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    if out:
        out.mkdir(parents=True, exist_ok=True)
    for (user, name), data in sorted(files.items(), key=lambda kv: kv[0][1]):
        h = amsdos_header(data)
        desc = (f"type={h['type']} load={h['load']:04X} exec={h['exec']:04X} len={h['length']:04X}"
                if h else "no AMSDOS header")
        print(f"{name:14} user={user} size={len(data):6}  {desc}")
        if out:
            safe = "".join(c if c.isalnum() or c in "._-" else "_" for c in name)
            (out / (safe + ".raw")).write_bytes(data)
            (out / safe).write_bytes(data[128:128 + h["length"]] if h else data)

