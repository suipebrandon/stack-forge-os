"""Read Windows files without running them: names, icons and shortcuts.

The files come from anywhere, so every number in them is checked by Python's
own bounds, and any nonsense simply gives an empty answer.
"""
import mmap
import re
import struct

ICON, GROUP_ICON, VERSION = 3, 14, 16
SETUP_MARKS = (b"Nullsoft.NSIS", b"NullsoftInst", b"Inno Setup", b"InstallShield", b".wixburn", b"WixBundle",
               b"Advanced Installer", b"Squirrel")
SETUP_WORDS = re.compile(r"setup|install", re.I)


def kind(path):
    """'exe', 'msi', or None for anything that is not a Windows program."""
    with open(path, "rb") as file:
        start = file.read(8)
    if start[:2] == b"MZ":
        return "exe"
    return "msi" if start == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" and str(path).lower().endswith(".msi") else None


def _resources(data):
    """{type: [(id, bytes)]} from the resource section of an .exe file."""
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe:pe + 4] != b"PE\0\0":
        return {}
    count, optional = struct.unpack_from("<H", data, pe + 6)[0], struct.unpack_from("<H", data, pe + 20)[0]
    head = pe + 24
    directory = head + (112 if struct.unpack_from("<H", data, head)[0] == 0x20B else 96) + 16
    where = struct.unpack_from("<I", data, directory)[0]
    sections = [struct.unpack_from("<IIII", data, head + optional + 40 * i + 8) for i in range(min(count, 96))]

    def offset(address):
        for size, start, raw_size, raw in sections:
            if start <= address < start + max(size, raw_size):
                return address - start + raw
        raise ValueError("address outside the file")

    if not where:
        return {}
    root, found = offset(where), {}

    def entries(table):
        named, numbered = struct.unpack_from("<HH", data, table + 12)
        for i in range(min(named + numbered, 512)):
            yield struct.unpack_from("<II", data, table + 16 + 8 * i)

    for kind_id, types in entries(root):
        if kind_id not in (ICON, GROUP_ICON, VERSION) or not types >> 31:
            continue
        for item_id, names in entries(root + (types & 0x7FFFFFFF)):
            if not names >> 31:
                continue
            for _, leaf in entries(root + (names & 0x7FFFFFFF)):
                address, size = struct.unpack_from("<II", data, root + leaf)
                start = offset(address)
                found.setdefault(kind_id, []).append((item_id, data[start:start + min(size, 4_000_000)]))
                break  # one language is enough
    return found


def _open(path):
    with open(path, "rb") as file:
        return mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ)


def name(path):
    """The product name written inside an .exe file, or ''."""
    try:
        with _open(path) as data:
            for _, block in _resources(data).get(VERSION, []):
                text = block.decode("utf-16-le", "replace")
                for key in ("ProductName", "FileDescription"):
                    match = re.search(key + "\0+([^\0]{1,80})", text)
                    if match and match[1].strip():
                        return " ".join(match[1].split())
    except (OSError, ValueError, IndexError, struct.error):
        pass
    return ""


def icon(path):
    """(file ending, bytes) of the largest icon in an .exe file, or None."""
    try:
        with _open(path) as data:
            found = _resources(data)
            pictures, best = dict(found.get(ICON, [])), None
            for _, group in found.get(GROUP_ICON, [])[:1]:
                for i in range(min(struct.unpack_from("<H", group, 4)[0], 64)):
                    entry = group[6 + 14 * i:20 + 14 * i]
                    width, bits = entry[0] or 256, struct.unpack_from("<H", entry, 6)[0]
                    picture = pictures.get(struct.unpack_from("<H", entry, 12)[0])
                    if picture and (best is None or (width, bits) > best[0]):
                        best = ((width, bits), entry, picture)
            if best is None:
                return None
            _, entry, picture = best
            if picture.startswith(b"\x89PNG"):
                return "png", picture
            head = struct.pack("<HHH", 0, 1, 1) + entry[:8] + struct.pack("<II", len(picture), 22)
            return "ico", head + picture
    except (OSError, ValueError, IndexError, struct.error):
        return None


def installs(path):
    """True if this looks like an installer, False if it looks like the app itself."""
    if kind(path) == "msi" or SETUP_WORDS.search(str(path).rsplit("/", 1)[-1]) or SETUP_WORDS.search(name(path)):
        return True
    with _open(path) as data:
        return any(data.find(mark) >= 0 for mark in SETUP_MARKS)


def shortcut(path):
    """(Windows path, arguments) from a .lnk file, or None."""
    try:
        with open(path, "rb") as file:
            data = file.read(100_000)
        if data[:4] != b"L\0\0\0":
            return None
        flags, at, target = struct.unpack_from("<I", data, 20)[0], 76, None
        if flags & 1:  # list of ids
            at += 2 + struct.unpack_from("<H", data, at)[0]
        if flags & 2:  # link info
            size, head, kinds, _, local = struct.unpack_from("<IIIII", data, at)
            if kinds & 1:
                if head >= 0x24:
                    start = at + struct.unpack_from("<I", data, at + 28)[0]
                    target = data[start:at + size].decode("utf-16-le", "replace").split("\0")[0]
                else:
                    target = data[at + local:at + size].split(b"\0")[0].decode("cp1252", "replace")
            at += size
        texts = {}
        for bit, key in ((4, "name"), (8, "relative"), (16, "folder"), (32, "arguments"), (64, "icon")):
            if flags & bit:
                length = struct.unpack_from("<H", data, at)[0] * (2 if flags & 128 else 1)
                texts[key] = data[at + 2:at + 2 + length].decode("utf-16-le" if flags & 128 else "cp1252", "replace")
                at += 2 + length
        return (target, texts.get("arguments", "")) if target else None
    except (OSError, ValueError, struct.error):
        return None
