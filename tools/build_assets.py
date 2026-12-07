"""Build the game's audio and font assets from their original sources.

This script documents exactly where every asset comes from and how it
was processed, so the asset folder can be rebuilt at any time.

Sources (all free to use, see connectfour/assets/CREDITS.md):
    Kenney audio packs, CC0      https://kenney.nl/assets
        casino-audio, interface-sounds, ui-audio, music-jingles
    Kevin MacLeod music, CC BY 4.0   https://incompetech.com
        "Lobby Time", "Airport Lounge"
    Inter typeface, SIL OFL 1.1      https://rsms.me/inter

Processing is mastering only (no sound is synthesised):
    * level matching: every sound is brought to a target loudness
      for its group, so no effect is much louder than its siblings;
    * the gain is capped so no peak goes above -3 dBFS, which removes
      the clipping some of the original files have without a limiter
      (a limiter would dull the sharp attack of the disc sounds);
    * positional sounds (the discs) are mixed to mono, so the game can
      place them anywhere in the stereo field;
    * everything is resampled to 44.1 kHz; sound effects are stored as
      16-bit WAV (lossy codecs smear the sharp clicks of the discs and
      push their peaks into clipping), music as Ogg Vorbis.

Usage:
    python tools/build_assets.py KENNEY_DIR MUSIC_DIR

KENNEY_DIR holds the unzipped packs, one folder per pack; MUSIC_DIR
holds lobby.mp3 and lounge.mp3 downloaded from incompetech.com.
"""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "connectfour" / "assets"
SFX_DIR = ASSETS / "sfx"
MUSIC_DIR = ASSETS / "music"
FONT_DIR = ASSETS / "fonts"

# name in the game: (pack, [source files], target RMS dBFS, mono)
SOUNDS = {
    "disc_land_board": ("casino-audio",
                        ["chip-lay-1", "chip-lay-2", "chip-lay-3"],
                        -21.0, True),
    "disc_land_disc": ("casino-audio",
                       ["chips-collide-1", "chips-collide-2",
                        "chips-collide-3", "chips-collide-4"],
                       -21.0, True),
    "disc_bounce": ("casino-audio",
                    ["chips-stack-2", "chips-stack-5", "chips-stack-6"],
                    -27.0, True),
    "board_clear": ("casino-audio",
                    ["chips-handle-1", "chips-handle-2", "chips-handle-5",
                     "chips-handle-6"],
                    -22.0, True),
    "disc_pickup": ("casino-audio", ["chips-handle-3", "chips-handle-4"],
                    -24.0, True),
    "ui_hover": ("interface-sounds", ["tick_001"], -26.0, False),
    "ui_click": ("interface-sounds", ["click_001"], -22.0, False),
    "ui_confirm": ("interface-sounds", ["confirmation_001"], -20.0, False),
    "ui_back": ("interface-sounds", ["back_002"], -22.0, False),
    "ui_toggle": ("interface-sounds", ["toggle_002"], -22.0, False),
    "ui_slider": ("interface-sounds", ["tick_002"], -26.0, False),
    "ui_open": ("interface-sounds", ["maximize_008"], -22.0, False),
    "ui_close": ("interface-sounds", ["minimize_008"], -22.0, False),
    "ui_error": ("interface-sounds", ["error_004"], -20.0, False),
    "hint": ("interface-sounds", ["glass_001"], -20.0, False),
    "win_tick": ("interface-sounds",
                 ["glass_002", "glass_003", "glass_005", "glass_006"],
                 -22.0, False),
    "screenshot": ("interface-sounds", ["select_003"], -22.0, False),
    "jingle_win": ("music-jingles", ["jingles_SAX02"], -16.0, False),
    "jingle_lose": ("music-jingles", ["jingles_SAX01"], -18.0, False),
    "jingle_draw": ("music-jingles", ["jingles_SAX03"], -18.0, False),
    "jingle_achievement": ("music-jingles", ["jingles_STEEL10"], -18.0,
                           False),
}

# file name in the game: (source file, gain in dB to reach about -20 LUFS)
MUSIC = {
    "menu.ogg": ("lobby.mp3", -3.2),
    "game.ogg": ("lounge.mp3", -4.2),
}

PEAK_CEILING = -3.0  # dBFS

FONTS = [
    "Inter-Regular.otf", "Inter-Medium.otf", "Inter-SemiBold.otf",
    "Inter-Bold.otf", "InterDisplay-Bold.otf", "InterDisplay-Black.otf",
]
SYSTEM_FONT_DIR = Path("/usr/share/fonts/opentype/inter")
FONT_COPYRIGHT = Path("/usr/share/doc/fonts-inter/copyright")


def find(pack_dir, stem):
    """Return the path of the first .ogg file called stem in a pack."""
    matches = sorted(pack_dir.rglob(f"{stem}.ogg"))
    if not matches:
        raise FileNotFoundError(f"{stem}.ogg not found in {pack_dir}")
    return matches[0]


def levels_db(path):
    """Return the (RMS, peak) level of a sound file in dBFS."""
    # Measured on 32-bit float samples: the 16-bit "volumedetect" filter
    # cannot see peaks above 0 dBFS, and some source files have them.
    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path),
         "-af", "aformat=sample_fmts=flt,astats=measure_overall="
                "Peak_level+RMS_level:measure_perchannel=none",
         "-f", "null", "-"],
        capture_output=True, text=True, check=True)
    rms = re.search(r"RMS level dB: (-?[\d.]+)", result.stderr)
    peak = re.search(r"Peak level dB: (-?[\d.]+)", result.stderr)
    return float(rms.group(1)), float(peak.group(1))


def convert(source, target, gain_db, mono):
    """Apply gain, then write the sound as 44.1 kHz 16-bit WAV."""
    channels = ["-ac", "1"] if mono else ["-ac", "2"]
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(source),
         "-af", f"volume={gain_db:.2f}dB",
         "-ar", "44100", *channels, "-c:a", "pcm_s16le", str(target)],
        check=True)


def build_sounds(kenney_dir):
    """Convert all sound effects and write the sound manifest."""
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for name, (pack, stems, target, mono) in SOUNDS.items():
        files = []
        for i, stem in enumerate(stems, start=1):
            source = find(kenney_dir / pack, stem)
            rms, peak = levels_db(source)
            gain = min(target - rms, PEAK_CEILING - peak)
            out_name = f"{name}_{i}.wav"
            convert(source, SFX_DIR / out_name, gain, mono)
            files.append(out_name)
            print(f"  {out_name:28s} <- {pack}/{stem} ({gain:+.1f} dB)")
        manifest[name] = files
    (SFX_DIR / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def build_music(music_dir):
    """Convert the music tracks to Ogg Vorbis at a common loudness."""
    MUSIC_DIR.mkdir(parents=True, exist_ok=True)
    for out_name, (source, gain) in MUSIC.items():
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(music_dir / source),
             "-af", f"volume={gain}dB", "-ar", "44100", "-ac", "2",
             "-c:a", "libvorbis", "-q:a", "5", str(MUSIC_DIR / out_name)],
            check=True)
        print(f"  {out_name:28s} <- {source} ({gain:+.1f} dB)")


def build_fonts():
    """Copy the Inter font files and their licence."""
    FONT_DIR.mkdir(parents=True, exist_ok=True)
    for name in FONTS:
        shutil.copy2(SYSTEM_FONT_DIR / name, FONT_DIR / name)
        print(f"  {name}")
    text = FONT_COPYRIGHT.read_text(encoding="utf-8")
    start = text.index("License: OFL-1.1\n")
    end = text.index("\nLicense:", start + 1)
    lines = []
    for line in text[start:end].splitlines()[1:]:
        line = line[1:] if line.startswith(" ") else line
        lines.append("" if line == "." else line)
    header = ("Inter typeface\n"
              "Copyright 2016-2023 The Inter Project Authors\n"
              "https://github.com/rsms/inter\n\n"
              "SIL OPEN FONT LICENSE Version 1.1\n\n")
    (FONT_DIR / "OFL.txt").write_text(header + "\n".join(lines) + "\n",
                                      encoding="utf-8")


def main():
    """Rebuild every asset."""
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(1)
    kenney_dir, music_dir = Path(sys.argv[1]), Path(sys.argv[2])
    print("Sound effects:")
    build_sounds(kenney_dir)
    print("Music:")
    build_music(music_dir)
    print("Fonts:")
    build_fonts()


if __name__ == "__main__":
    main()
