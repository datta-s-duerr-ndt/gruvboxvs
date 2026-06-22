"""
add_resharper_cpp.py — inject 42 ReSharper C++ semantic color entries into each gruvbox .vstheme.

The R# C++ classification names are taken verbatim from the Catppuccin fork reference
(E:\\source\\repos\\visual-studio, feat/resharper-cpp-colors branch).

Each C++ classification is mapped to an analogous existing C# classification in the same
file so that light/dark variants adapt automatically.  Exception: keywords use a fixed
orange color (not red, which is reserved for errors in this theme).

Orange constants per theme family:
  Dark  themes: FFFE8019  (#FE8019 — gruvbox bright orange)
  Light themes: FFAF3A03  (#AF3A03 — gruvbox faded orange)

Color source mappings  (all sourced from foreground of the named C# classification):
  types (Class/Struct/Union/Enum/Concept/Typedef/Deduction Guide Identifier)
                             <- class name
  Template Parameter         <- type parameter name
  Module / Namespace         <- namespace name
  Enum Enumerator            <- enum member name
  Constant                   <- constant name
  Fields (4 variants)        <- field name
  Variables / Dependent (3)  <- local name
  Parameters (2 variants)    <- parameter name
  Functions (6 variants)     <- method name
  Overloaded Operator        <- Operator
  Preprocessor Macro (2)     <- property name
  Integer / Float Literal    <- Number
  String / Character Literal <- string - verbatim
  Doxygen Comment            <- xml doc comment - text
  Doxygen Command            <- property name
  Doxygen Command Value      <- field name

Run from the repo root:
    python tools/add_resharper_cpp.py
"""

import pathlib
import re

GRUVBOX_DIR = pathlib.Path(__file__).parent.parent / "gruvboxvs"
VSTHEME_PATTERN = "gruvbox-*.vstheme"

ROSLYN_CATEGORY_GUID = "{75A05685-00A8-4DED-BAE5-E7A50BFA929A}"

# Orange constants (AARRGGBB)
ORANGE_DARK  = "FFFE8019"
ORANGE_LIGHT = "FFAF3A03"

# -------------------------------------------------------------------------
# 42 ReSharper C++ classification names and their color source
# -------------------------------------------------------------------------
# Each tuple: (classification_name, source_color_name_or_None)
# None means "use orange" (keyword group).
CLASSIFICATIONS = [
    # Keywords — fixed orange, no Roslyn source
    ("ReSharper C++ Keyword",                              None),
    ("ReSharper C++ Builtin Type Keyword",                 None),
    ("ReSharper C++ Control Flow Keyword",                 None),
    ("ReSharper C++ Control Transfer Keyword",             None),
    ("ReSharper C++ This Keyword",                         None),
    # Types
    ("ReSharper C++ Class Identifier",                     "class name"),
    ("ReSharper C++ Struct Identifier",                    "class name"),
    ("ReSharper C++ Union Identifier",                     "class name"),
    ("ReSharper C++ Enum Identifier",                      "class name"),
    ("ReSharper C++ Concept Identifier",                   "class name"),
    ("ReSharper C++ Typedef Identifier",                   "class name"),
    ("ReSharper C++ Template Parameter Identifier",        "type parameter name"),
    ("ReSharper C++ Deduction Guide Identifier",           "class name"),
    # Namespace / module
    ("ReSharper C++ Module Identifier",                    "namespace name"),
    ("ReSharper C++ Namespace Identifier",                 "namespace name"),
    # Enum
    ("ReSharper C++ Enum Enumerator Identifier",           "enum member name"),
    # Constants and fields
    ("ReSharper C++ Constant Identifier",                  "constant name"),
    ("ReSharper C++ Class Field Identifier",               "field name"),
    ("ReSharper C++ Struct Field Identifier",              "field name"),
    ("ReSharper C++ Union Member Identifier",              "field name"),
    ("ReSharper C++ Static Field Identifier",              "field name"),
    # Variables
    ("ReSharper C++ Global Variable Identifier",           "local name"),
    ("ReSharper C++ Local Variable Identifier",            "local name"),
    ("ReSharper C++ Parameter Variable Identifier",        "parameter name"),
    ("ReSharper C++ Dependent Name Identifier",            "local name"),
    # Functions
    ("ReSharper C++ Global Function Identifier",           "method name"),
    ("ReSharper C++ Global Function Usage Identifier",     "method name"),
    ("ReSharper C++ Member Function Identifier",           "method name"),
    ("ReSharper C++ Member Function Usage Identifier",     "method name"),
    ("ReSharper C++ Static Member Function Identifier",    "method name"),
    ("ReSharper C++ Static Member Function Usage Identifier", "method name"),
    # Operators
    ("ReSharper C++ Overloaded Operator Identifier",       "Operator"),
    # Preprocessor — property name (blue) rather than red/orange
    ("ReSharper C++ Preprocessor Macro",                   "property name"),
    ("ReSharper C++ Preprocessor Macro Identifier",        "property name"),
    ("ReSharper C++ Preprocessor Macro Parameter Identifier", "parameter name"),
    # Literals
    ("ReSharper C++ Integer Literal",                      "Number"),
    ("ReSharper C++ Float Literal",                        "Number"),
    ("ReSharper C++ String Literal",                       "string - verbatim"),
    ("ReSharper C++ Character Literal",                    "string - verbatim"),
    # Doxygen
    ("ReSharper C++ Doxygen Comment",                      "xml doc comment - text"),
    ("ReSharper C++ Doxygen Command",                      "property name"),
    ("ReSharper C++ Doxygen Command Value",                "field name"),
]

assert len(CLASSIFICATIONS) == 42, f"Expected 42 entries, got {len(CLASSIFICATIONS)}"


# -------------------------------------------------------------------------
# Helpers
# -------------------------------------------------------------------------

def extract_fg_colors(vstheme_text: str) -> dict[str, str]:
    """
    Build a dict mapping color name → foreground AARRGGBB source.
    Scans the entire vstheme for <Color Name="X"> blocks that contain a
    CT_RAW foreground.
    """
    # Match multi-line blocks: <Color Name="X"> ... <Foreground ... Source="Y" />
    color_fg: dict[str, str] = {}
    pattern = re.compile(
        r'<Color Name="([^"]+)">'
        r'(?:.*?)'
        r'<Foreground[^/]*/?>',
        re.DOTALL
    )
    fg_source_pat = re.compile(r'<Foreground[^>]*Type="CT_RAW"[^>]*Source="([^"]+)"')

    # Iterate block by block using a state machine on lines
    lines = vstheme_text.splitlines()
    i = 0
    while i < len(lines):
        m = re.match(r'\s*<Color Name="([^"]+)">', lines[i])
        if m:
            color_name = m.group(1)
            # Look ahead up to 6 lines for a CT_RAW Foreground
            block = "\n".join(lines[i : i + 6])
            fm = fg_source_pat.search(block)
            if fm:
                color_fg[color_name] = fm.group(1)
        i += 1

    return color_fg


def build_color_xml(name: str, fg_source: str) -> list[str]:
    """Build the XML lines for one R# C++ color entry (fg-only, CT_INVALID bg)."""
    return [
        f'      <Color Name="{name}">',
        f'        <Background Type="CT_INVALID" Source="00000000" />',
        f'        <Foreground Type="CT_RAW" Source="{fg_source}" />',
        f'      </Color>',
    ]


def add_colors_to_vstheme(path: pathlib.Path) -> None:
    """Inject 42 R# C++ Color entries into the Roslyn MEF Items category."""
    is_light = "light" in path.name.lower()
    orange = ORANGE_LIGHT if is_light else ORANGE_DARK

    text = path.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=False)

    # --- build fg color lookup from this file ---
    fg_map = extract_fg_colors(text)

    # --- check existing names (idempotency) ---
    existing_names = {
        m.group(1)
        for m in (re.match(r'\s*<Color Name="([^"]+)">', l) for l in lines)
        if m
    }

    # --- find the Roslyn category's closing tag ---
    roslyn_line = None
    for i, line in enumerate(lines):
        if 'Roslyn Text Editor MEF Items' in line or (
            'GUID=' in line and ROSLYN_CATEGORY_GUID.lower() in line.lower()
        ):
            roslyn_line = i
            break
    if roslyn_line is None:
        print(f"  WARNING: could not find Roslyn MEF Items category in {path.name}")
        return

    # Find the </Category> that closes this category
    # All categories are at depth 1 (not nested), so just look for
    # the first '    </Category>' after roslyn_line.
    end_line = None
    for i in range(roslyn_line + 1, len(lines)):
        if re.match(r'\s*</Category>', lines[i]):
            end_line = i
            break
    if end_line is None:
        print(f"  WARNING: could not find closing </Category> in {path.name}")
        return

    # --- build new Color entries to insert ---
    new_entries: list[str] = []
    added = 0
    skipped = 0
    for cpp_name, source_name in CLASSIFICATIONS:
        if cpp_name in existing_names:
            skipped += 1
            continue
        if source_name is None:
            fg_source = orange
        else:
            if source_name not in fg_map:
                print(f"  WARNING: source color {source_name!r} not found, using orange")
                fg_source = orange
            else:
                fg_source = fg_map[source_name]
        new_entries.extend(build_color_xml(cpp_name, fg_source))
        added += 1

    if added == 0:
        print(f"  {path.name}: all {skipped} entries already present, nothing to do")
        return

    # Insert before the closing </Category>
    new_lines = lines[:end_line] + new_entries + lines[end_line:]
    # Preserve original line ending style
    line_ending = "\r\n" if "\r\n" in text else "\n"
    new_text = line_ending.join(new_lines) + line_ending
    path.write_text(new_text, encoding="utf-8")
    print(f"  {path.name}: added {added} entries ({skipped} already present)")


# -------------------------------------------------------------------------
# Main
# -------------------------------------------------------------------------

def run():
    vsthemes = sorted(GRUVBOX_DIR.glob(VSTHEME_PATTERN))
    if not vsthemes:
        print(f"ERROR: No .vstheme files found in {GRUVBOX_DIR}")
        return
    for path in vsthemes:
        add_colors_to_vstheme(path)
    print("Done.")


if __name__ == "__main__":
    run()
