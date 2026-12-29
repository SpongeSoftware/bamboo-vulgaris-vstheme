#!/usr/bin/env python3
"""
Regenerate the bamboo-vulgaris .vstheme files from a verified VS theme skeleton.

A working Visual Studio theme must use the exact category GUIDs and color names VS
registers internally, and (for VS 2026) include the Shell / ShellInternal Fluent
chrome categories. Rather than hand-author these, we start from the Catppuccin Mocha
theme — which is known to load and apply in VS 2022 and VS 2026 — and remap only its
palette to the bamboo.nvim palette for each style we ship. The verified structure
(categories, GUIDs, color names) is preserved; only CT_RAW color values change. The
build then compiles each .vstheme into a real pkgdef via
Microsoft.VisualStudio.VsixColorCompiler.

Both the dark "Bamboo (Vulgaris)" theme and the light "Bamboo (Vulgaris Light)" theme
are generated from the *same* skeleton — category GUIDs are VS-internal identifiers
that don't change between a light and a dark theme, only the color values painted
into them do. Each theme gets its own Theme GUID and a FallbackId pointing at the
matching built-in VS base theme (Dark or Light), so anything not explicitly
overridden here still inherits sane colors from VS itself.

Skeleton source:
  github.com/catppuccin/visual-studio :: "Catppuccin VS Themes/Catppuccin Mocha.vstheme"
  saved here as tools/CatppuccinMocha.skeleton.xml (the .xml extension keeps the build's
  VsixColorCompiler — which globs **/*.vstheme — from compiling the skeleton itself).

Usage:
  python3 tools/recolor.py
"""

import re
from pathlib import Path

# Standard built-in Visual Studio theme GUIDs, used as FallbackId so any category we
# don't override still inherits a sane color from the matching base theme.
FALLBACK_DARK = "{1ded0138-47ce-435e-84ef-9ec1f439b749}"
FALLBACK_LIGHT = "{de3dbbcd-f642-433c-8353-8f1df4370aba}"

MEF_CATEGORY = "Text Editor MEF Items"

# Each theme is defined by its own bamboo.nvim role palette (RRGGBB, no '#'). Role
# names mirror bamboo.nvim's palette.lua keys (bg0/bg1/.../fg/grey/purple/...), with
# the addition of LPUR — a muted accent for "operator - overloaded" syntax highlighting
# that bamboo.nvim itself doesn't define for either style; it's derived the same way
# for both themes (a tint of PURP distinguishable from the plain keyword color).
THEMES = [
    {
        "name": "Bamboo (Vulgaris)",
        "guid": "{b4e2f173-a8c5-4d6e-9f02-1b3c5d7e9f01}",
        "fallback": FALLBACK_DARK,
        "output": "bamboo-vulgaris.vstheme",
        # bamboo.nvim "vulgaris" (dark) palette
        "roles": {
            "BG_D": "1C1E1B", "BG0": "252623", "BG1": "2F312C", "BG2": "383B35", "BG3": "3A3D37",
            "FG": "F1E9D2", "GREY": "5B5E5A", "LGRY": "838781",
            "RED": "E75A7C", "GREEN": "8FB573", "YELL": "DBB651", "BLUE": "57A5E5",
            "PURP": "AAAAFF", "LPUR": "C5C2EE", "CYAN": "70C2BE", "ORNG": "FF9966",
            "LBLU": "96C7EF", "BPUR": "DF73FF",
        },
    },
    {
        "name": "Bamboo (Vulgaris Light)",
        "guid": "{8ace80e7-4fc8-44f1-b41e-d215fbb652a3}",
        "fallback": FALLBACK_LIGHT,
        "output": "bamboo-vulgaris-light.vstheme",
        # bamboo.nvim "light" palette
        "roles": {
            "BG_D": "C7C7AF", "BG0": "FAFAE0", "BG1": "EAEAD0", "BG2": "E4E4CC", "BG3": "DADAC2",
            "FG": "3A4238", "GREY": "A1A7A0", "LGRY": "838781",
            "RED": "C72A3C", "GREEN": "27850B", "YELL": "A77B00", "BLUE": "1745D5",
            "PURP": "8A4ADF", "LPUR": "6B4A9C", "CYAN": "188A9E", "ORNG": "DF5926",
            "LBLU": "177FFF", "BPUR": "C810D0",
        },
    },
]


def catppuccin_map(roles: dict) -> dict:
    """Catppuccin Mocha swatch RRGGBB -> this theme's bamboo RRGGBB, by role."""
    r = roles
    return {
        # text
        "CDD6F4": r["FG"],      # text
        "BAC2DE": r["LGRY"],    # subtext1
        "939AB7": r["LGRY"],    # overlay2
        "7F849C": r["GREY"],    # overlay1 (comments)
        "6E738D": r["GREY"],    # overlay0
        # backgrounds
        "1E1E2E": r["BG0"],     # base
        "181825": r["BG_D"],    # mantle
        "11111B": r["BG_D"],    # crust
        "313244": r["BG1"],     # surface0
        "45475A": r["BG2"],     # surface1
        "586078": r["BG3"],     # surface2
        # accents (by role)
        "CBA6F7": r["PURP"],    # mauve   -> keywords
        "CA9EE6": r["PURP"],    # mauve variant
        "F5C2E7": r["BPUR"],    # pink    -> type params
        "B4BEFE": r["LBLU"],    # lavender-> namespaces
        "F38BA8": r["RED"],     # red     -> errors / fields
        "EBA0AC": r["RED"],     # maroon
        "A6E3A1": r["GREEN"],   # green   -> strings / interfaces
        "F9E2AF": r["YELL"],    # yellow  -> types
        "FAB387": r["ORNG"],    # peach   -> numbers / constants
        "89B4FA": r["BLUE"],    # blue    -> methods
        "74C7EC": r["BLUE"],    # sapphire
        "8AADF4": r["BLUE"],    # (alt blue)
        "94E2D5": r["CYAN"],    # teal    -> properties
        "89DCEB": r["CYAN"],    # sky
    }


def semantic_colors(roles: dict) -> dict:
    """Extra Roslyn semantic classifications for the "Text Editor MEF Items" category."""
    r = roles
    return {
        "class name": r["YELL"], "struct name": r["YELL"], "enum name": r["YELL"],
        "delegate name": r["YELL"], "record class name": r["YELL"],
        "record struct name": r["YELL"], "module name": r["YELL"],
        "interface name": r["GREEN"], "type parameter name": r["BPUR"],
        "method name": r["BLUE"], "extension method name": r["BLUE"],
        "property name": r["CYAN"], "event name": r["CYAN"],
        "field name": r["RED"], "constant name": r["ORNG"], "enum member name": r["ORNG"],
        "local name": r["FG"], "parameter name": r["FG"],
        "namespace name": r["LBLU"], "label name": r["RED"],
        "keyword - control": r["PURP"], "operator - overloaded": r["LPUR"],
        "punctuation": r["LGRY"], "preprocessor text": r["LGRY"],
    }


def remap_color(argb: str, color_map: dict) -> str:
    alpha, rgb = argb[:2], argb[2:].upper()
    return alpha + color_map.get(rgb, rgb)


def add_semantic(xml: str, semantic: dict) -> str:
    cat_re = re.compile(
        r'(<Category Name="' + re.escape(MEF_CATEGORY) + r'"[^>]*>)(.*?)(</Category>)',
        re.DOTALL)
    m = cat_re.search(xml)
    if not m:
        return xml
    head, body, tail = m.groups()
    additions = []
    for name, rgb in semantic.items():
        if f'Name="{name}"' in body:
            continue
        additions.append(
            f'      <Color Name="{name}">\n'
            f'        <Background Type="CT_AUTOMATIC" Source="00000000" />\n'
            f'        <Foreground Type="CT_RAW" Source="FF{rgb}" />\n'
            f'      </Color>\n')
    return xml[:m.start()] + head + body + "".join(additions) + tail + xml[m.end():]


def build_theme(skeleton_text: str, theme: dict) -> str:
    roles = theme["roles"]
    color_map = catppuccin_map(roles)

    xml = re.sub(r'Source="([0-9A-Fa-f]{8})"',
                 lambda m: f'Source="{remap_color(m.group(1), color_map)}"', skeleton_text)

    # Editor body text should be this theme's fg, not whatever Mocha's text swatch maps to.
    xml = re.sub(
        r'(<Color Name="Plain Text">.*?<Foreground Type="CT_RAW" Source=")[0-9A-Fa-f]{8}(")',
        rf'\g<1>FF{roles["FG"]}\g<2>', xml, flags=re.DOTALL)

    xml = add_semantic(xml, semantic_colors(roles))
    xml = re.sub(
        r'<Theme\b[^>]*>',
        f'<Theme Name="{theme["name"]}" GUID="{theme["guid"]}" FallbackId="{theme["fallback"]}">',
        xml, count=1)
    return xml


def main():
    here = Path(__file__).resolve().parent
    skeleton = here / "CatppuccinMocha.skeleton.xml"
    skeleton_text = skeleton.read_text(encoding="utf-8")

    for theme in THEMES:
        xml = build_theme(skeleton_text, theme)
        out = here.parent / theme["output"]
        out.write_text(xml, encoding="utf-8")
        print(f"Wrote {out} ({len(xml.splitlines())} lines)")


if __name__ == "__main__":
    main()
