"""
pkgdef_to_vstheme.py — convert gruvboxvs binary .pkgdef files to human-readable .vstheme XML.

Blob encoding (verified by manual byte-tracing against known gruvbox color values):

  [total_size: 4 bytes LE]   Total blob size including this field.
  [version:    4 bytes LE]   Always 11 (0x0B).
  [cat_count:  4 bytes LE]   Always 1.
  [cat_GUID:   16 bytes]     .NET mixed-endian GUID layout.
  [entry_count:4 bytes LE]   Number of color entries that follow.

  Each entry (NO NUL terminator after name):
    [name_len: 4 bytes LE]   Exact byte count of name (no NUL counted).
    [name:     name_len bytes]  ASCII color name.
    [bg_flag:  1 byte]       1 = explicit bg color follows; 0 = absent.
    [bg_RGBA:  4 bytes]      R, G, B, A — only present when bg_flag=1.
    [fg_flag:  1 byte]       1 = explicit fg color follows; 0 = absent.
    [fg_RGBA:  4 bytes]      R, G, B, A — only present when fg_flag=1.

  RGBA → AARRGGBB for vstheme: Source="%02X%02X%02X%02X" % (A, R, G, B).

  The vstheme XML element order (Background then Foreground) matches the blob
  field order (bg_flag/bg then fg_flag/fg).  When a flag is 0, the element is
  omitted (matching Catppuccin's convention for absent colors).

Run from the repo root:
    python tools/pkgdef_to_vstheme.py
"""

import re
import struct
import pathlib

GRUVBOX_DIR = pathlib.Path(__file__).parent.parent / "gruvboxvs"
PKGDEF_PATTERN = "gruvbox-*.pkgdef"


# ---------------------------------------------------------------------------
# GUID helpers
# ---------------------------------------------------------------------------

def net_guid_bytes_to_str(data: bytes) -> str:
    """Convert 16 bytes in .NET mixed-endian GUID layout to {XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX}."""
    d1 = struct.unpack_from("<I", data, 0)[0]
    d2 = struct.unpack_from("<H", data, 4)[0]
    d3 = struct.unpack_from("<H", data, 6)[0]
    d4 = data[8:16].hex().upper()
    return "{%08X-%04X-%04X-%s-%s}" % (d1, d2, d3, d4[:4], d4[4:])


def rgba_to_aarrggbb(r: int, g: int, b: int, a: int) -> str:
    """Convert on-disk R,G,B,A bytes to AARRGGBB hex string (vstheme format)."""
    return f"{a:02X}{r:02X}{g:02X}{b:02X}"


# ---------------------------------------------------------------------------
# Blob decoder
# ---------------------------------------------------------------------------

def decode_blob(blob_bytes: bytes) -> tuple[str, list[dict]]:
    """
    Decode a 'Data'=hex: blob.

    Returns (category_guid_str, entries) where each entry is:
      {'name': str, 'bg': str|None, 'fg': str|None}
    bg/fg are AARRGGBB strings when present, None when absent.
    """
    if len(blob_bytes) < 32:
        raise ValueError(f"Blob too short: {len(blob_bytes)} bytes")

    total_size = struct.unpack_from("<I", blob_bytes, 0)[0]
    if total_size != len(blob_bytes):
        raise ValueError(
            f"Blob size mismatch: header says {total_size}, actual {len(blob_bytes)}"
        )

    version = struct.unpack_from("<I", blob_bytes, 4)[0]
    if version != 11:
        raise ValueError(f"Unexpected blob version: {version}")

    cat_guid = net_guid_bytes_to_str(blob_bytes[12:28])
    entry_count = struct.unpack_from("<I", blob_bytes, 28)[0]

    pos = 32  # start of entries (fixed 32-byte header)
    entries = []
    for i in range(entry_count):
        if pos + 4 > len(blob_bytes):
            raise ValueError(f"Entry {i}: unexpected end of blob at pos {pos}")

        name_len = struct.unpack_from("<I", blob_bytes, pos)[0]
        pos += 4
        name = blob_bytes[pos : pos + name_len].decode("ascii")
        pos += name_len  # NO NUL terminator

        # Background flag + color (bg comes first in the blob)
        bg_flag = blob_bytes[pos]
        pos += 1
        bg = None
        if bg_flag == 1:
            r, g, b, a = blob_bytes[pos], blob_bytes[pos + 1], blob_bytes[pos + 2], blob_bytes[pos + 3]
            bg = rgba_to_aarrggbb(r, g, b, a)
            pos += 4

        # Foreground flag + color
        fg_flag = blob_bytes[pos]
        pos += 1
        fg = None
        if fg_flag == 1:
            r, g, b, a = blob_bytes[pos], blob_bytes[pos + 1], blob_bytes[pos + 2], blob_bytes[pos + 3]
            fg = rgba_to_aarrggbb(r, g, b, a)
            pos += 4

        entries.append({"name": name, "bg": bg, "fg": fg})

    return cat_guid, entries


# ---------------------------------------------------------------------------
# .pkgdef parser
# ---------------------------------------------------------------------------

def parse_pkgdef(path: pathlib.Path) -> dict:
    """
    Parse a .pkgdef file.
    Returns:
      {
        'theme_guid':  str,    # e.g. '{21191256-...}'
        'name':        str,    # theme display name
        'fallback_id': str,    # FallbackId GUID
        'categories': [
          {'name': str, 'guid': str, 'entries': [{'name', 'bg', 'fg'}]}
        ]
      }
    """
    text = path.read_text(encoding="utf-8-sig")  # strips BOM if present
    lines = text.splitlines()

    # --- root block (first non-blank 4 lines) ---
    root_match = re.match(r'^\[\$RootKey\$\\Themes\\(\{[^}]+\})\]', lines[0])
    if not root_match:
        raise ValueError(f"Cannot parse root key in {path.name}")
    theme_guid = root_match.group(1)

    name = ""
    fallback_id = ""
    for line in lines[1:5]:
        m = re.match(r'^"Name"="(.+)"', line)
        if m:
            name = m.group(1)
        m = re.match(r'^"FallbackId"="(\{[^}]+\})"', line)
        if m:
            fallback_id = m.group(1)

    # --- category blocks ---
    # Each block: [$RootKey$\Themes\{GUID}\CategoryName] followed by "Data"=hex:...
    cat_key_re = re.compile(
        r'^\[\$RootKey\$\\Themes\\[^]]+\\(.+)\]$'
    )
    data_re = re.compile(r'^"Data"=hex:(.+)$')

    categories = []
    i = 0
    while i < len(lines):
        m = cat_key_re.match(lines[i])
        if m:
            cat_name = m.group(1)
            # scan ahead for the Data= line (should be immediately next non-blank)
            j = i + 1
            while j < len(lines) and lines[j].strip() == "":
                j += 1
            if j < len(lines):
                dm = data_re.match(lines[j])
                if dm:
                    hex_str = dm.group(1).replace(",", "").replace(" ", "")
                    blob = bytes.fromhex(hex_str)
                    cat_guid, entries = decode_blob(blob)
                    categories.append(
                        {"name": cat_name, "guid": cat_guid, "entries": entries}
                    )
                    i = j + 1
                    continue
        i += 1

    return {
        "theme_guid": theme_guid,
        "name": name,
        "fallback_id": fallback_id,
        "categories": categories,
    }


# ---------------------------------------------------------------------------
# .vstheme XML writer
# ---------------------------------------------------------------------------

def build_vstheme_xml(theme_data: dict) -> str:
    """
    Build a .vstheme XML string.
    Element order: <Background> then <Foreground> (matches blob field order).
    Absent colors (flag=0) are omitted rather than written as CT_INVALID.
    """
    lines = ['<?xml version="1.0" encoding="utf-8"?>']
    lines.append("<Themes>")
    lines.append(
        f'  <Theme Name="{theme_data["name"]}" '
        f'GUID="{theme_data["theme_guid"]}" '
        f'BaseGUID="{theme_data["fallback_id"]}">'
    )

    for cat in theme_data["categories"]:
        lines.append(f'    <Category Name="{cat["name"]}" GUID="{cat["guid"]}">')
        for entry in cat["entries"]:
            lines.append(f'      <Color Name="{entry["name"]}">')
            if entry["bg"] is not None:
                lines.append(f'        <Background Type="CT_RAW" Source="{entry["bg"]}" />')
            if entry["fg"] is not None:
                lines.append(f'        <Foreground Type="CT_RAW" Source="{entry["fg"]}" />')
            lines.append("      </Color>")
        lines.append("    </Category>")

    lines.append("  </Theme>")
    lines.append("</Themes>")
    # Use Windows-style CRLF to match typical VS/MSBuild file expectations
    return "\r\n".join(lines) + "\r\n"


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def convert_all():
    pkgdefs = sorted(GRUVBOX_DIR.glob(PKGDEF_PATTERN))
    if not pkgdefs:
        print(f"ERROR: No .pkgdef files found in {GRUVBOX_DIR}")
        return

    for pkgdef_path in pkgdefs:
        print(f"Converting {pkgdef_path.name} ...")
        theme_data = parse_pkgdef(pkgdef_path)
        vstheme_path = pkgdef_path.with_suffix(".vstheme")
        xml_str = build_vstheme_xml(theme_data)
        vstheme_path.write_text(xml_str, encoding="utf-8")
        total_colors = sum(len(c["entries"]) for c in theme_data["categories"])
        print(
            f"  -> {vstheme_path.name}: {len(theme_data['categories'])} categories, "
            f"{total_colors} color entries"
        )
    print("Done.")


if __name__ == "__main__":
    convert_all()
