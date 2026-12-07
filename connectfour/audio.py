"""Sound system: recorded samples, stereo placement, music and ducking.

* Every effect has several recorded variations; the same one is never
  played twice in a row, so repeated actions do not sound mechanical.
* Effects can be placed in the stereo field (a disc dropped in the left
  column is heard on the left) with constant-power panning.
* Music cross-fades between the menu and the game, ducks under the
  win and lose jingles, and fades down when the window loses focus.
"""

import json
import math
import random

import pygame


class Audio:
    """Loads the sound bank and plays effects and music."""

    def __init__(self, sfx_dir, music_dir):
        """Open the mixer; stay silent if there is no audio device."""
        self.enabled = True
        try:
            pygame.mixer.init(44100, -16, 2, 512)
            pygame.mixer.set_num_channels(32)
        except pygame.error:
            self.enabled = False
        self.music_dir = music_dir
        self.bank = {}
        self.last = {}
        self.sfx_volume = 0.9
        self.music_volume = 0.45
        self.muted = False
        self.track = None
        self.next_track = None
        self.fade = 1.0           # 0..1 position of the music fade
        self.fading_out = False
        self.duck = 1.0
        self.duck_timer = 0.0
        self.focus = 1.0
        if not self.enabled:
            return
        manifest = json.loads((sfx_dir / "manifest.json").read_text())
        for name, files in manifest.items():
            self.bank[name] = [pygame.mixer.Sound(str(sfx_dir / f))
                               for f in files]

    def play(self, name, volume=1.0, pan=0.0):
        """Play an effect; ``pan`` goes from -1 (left) to 1 (right)."""
        if not self.enabled or self.muted or name not in self.bank:
            return
        options = self.bank[name]
        index = random.randrange(len(options))
        if len(options) > 1 and index == self.last.get(name):
            index = (index + 1) % len(options)
        self.last[name] = index
        channel = pygame.mixer.find_channel(True)
        if channel is None:
            return
        level = max(0.0, min(1.0, volume * self.sfx_volume))
        angle = (max(-1.0, min(1.0, pan)) + 1) * math.pi / 4
        channel.set_volume(level * math.cos(angle) * 1.41,
                           level * math.sin(angle) * 1.41)
        channel.play(options[index])

    def duck_music(self, seconds=2.4):
        """Lower the music for a moment (under a jingle)."""
        self.duck_timer = seconds

    def set_focus(self, focused):
        """Fade the music down while the window is in the background."""
        self.focus = 1.0 if focused else 0.35

    def toggle_mute(self):
        """Mute or unmute everything."""
        self.muted = not self.muted

    def music(self, name):
        """Cross-fade to a music track (file name in the music folder)."""
        if not self.enabled or name == self.track:
            return
        if self.track is None:
            self._start(name)
        else:
            self.next_track = name
            self.fading_out = True

    def _start(self, name):
        """Start a track from silence."""
        try:
            pygame.mixer.music.load(str(self.music_dir / name))
            pygame.mixer.music.set_volume(0.0)
            pygame.mixer.music.play(-1)
        except pygame.error:
            return
        self.track = name
        self.fade = 0.0
        self.fading_out = False

    def update(self, dt):
        """Advance fades; call once per frame."""
        if not self.enabled:
            return
        if self.fading_out:
            self.fade -= dt / 0.7
            if self.fade <= 0:
                self._start(self.next_track)
        else:
            self.fade = min(1.0, self.fade + dt / 1.2)
        if self.duck_timer > 0:
            self.duck_timer -= dt
            target = 0.3
        else:
            target = 1.0
        self.duck += (target - self.duck) * min(1.0, dt * 6)
        level = (0.0 if self.muted else self.music_volume * self.fade
                 * self.duck * self.focus)
        pygame.mixer.music.set_volume(max(0.0, level))
