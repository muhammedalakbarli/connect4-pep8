"""Sprites drawn with numpy: anti-aliased, shaded, generated at start-up.

Every shape uses a signed distance field, so edges are smooth without
supersampling, and lighting comes from a single light at the top left.
"""

import numpy as np
import pygame

LIGHT = (-0.45, -0.89)          # direction towards the light (screen axes)
RNG = np.random.default_rng(7)


def _rgb(color):
    """Convert a 0-255 colour tuple to a float array."""
    return np.array(color[:3], dtype=np.float32) / 255.0


def _cov(dist):
    """Pixel coverage for a signed distance (negative = inside)."""
    return np.clip(0.5 - dist, 0.0, 1.0)


def _smooth(a, b, x):
    """Smoothstep from a to b."""
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _grid(w, h):
    """Pixel-centre coordinates."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return x + 0.5, y + 0.5


def to_surface(rgb, alpha=None):
    """Turn float arrays into a pygame surface (alpha optional)."""
    h, w = rgb.shape[:2]
    rgb = np.clip(rgb, 0, 1)
    if alpha is None:
        data = (rgb * 255 + 0.5).astype(np.uint8)
        return pygame.image.frombytes(data.tobytes(), (w, h), "RGB").convert()
    data = np.dstack([rgb, np.clip(alpha, 0, 1)[..., None]])
    data = (data * 255 + 0.5).astype(np.uint8)
    surf = pygame.image.frombytes(data.tobytes(), (w, h), "RGBA")
    return surf.convert_alpha()


def background(w, h, top, bottom, glow, glow_center):
    """Vertical gradient, a soft light behind the board and a vignette."""
    x, y = _grid(w, h)
    t = (y / h)[..., None]
    rgb = _rgb(top) * (1 - t) + _rgb(bottom) * t
    gx, gy = glow_center
    d = np.hypot((x - gx) / (w * 0.42), (y - gy) / (h * 0.55))
    rgb += _rgb(glow) * np.exp(-d * d)[..., None] * 0.9
    v = np.hypot((x - w / 2) / (w * 0.7), (y - h / 2) / (h * 0.7))
    rgb *= (1 - 0.35 * np.clip(v - 0.55, 0, 1))[..., None]
    rgb += (RNG.random((h, w, 1)) - 0.5) / 255 * 1.6   # dither
    return to_surface(rgb)


def board_front(cols, rows, cell, pad, hole_r, top, bottom):
    """The board's front plate: holes, bevels and the shadow in holes."""
    w, h = cols * cell + 2 * pad, rows * cell + 2 * pad
    x, y = _grid(w, h)
    radius = 26.0
    qx = np.abs(x - w / 2) - (w / 2 - radius)
    qy = np.abs(y - h / 2) - (h / 2 - radius)
    body_d = (np.hypot(np.maximum(qx, 0), np.maximum(qy, 0))
              + np.minimum(np.maximum(qx, qy), 0) - radius)

    col = np.clip((x - pad) // cell, 0, cols - 1)
    row = np.clip((y - pad) // cell, 0, rows - 1)
    dx = x - (pad + col * cell + cell / 2)
    dy = y - (pad + row * cell + cell / 2)
    dist = np.maximum(np.hypot(dx, dy), 1e-3)
    nx, ny = dx / dist, dy / dist
    hole_d = dist - hole_r
    lx, ly = LIGHT

    t = (y / h)[..., None]
    rgb = _rgb(top) * (1 - t) + _rgb(bottom) * t

    # Bevel sloping into every hole: lit at the bottom, dark at the top.
    s = np.clip(1 - hole_d / 8.0, 0, 1) * (hole_d >= -0.5)
    shade = -(nx * lx + ny * ly) * s ** 1.6
    rgb = rgb * (1 + 0.5 * shade[..., None])
    rgb += 0.12 * np.clip(shade, 0, 1)[..., None] ** 2

    # Rounded outer edge.
    gy, gx = np.gradient(body_d)
    se = np.clip(1 + body_d / 7.0, 0, 1) * (body_d <= 0.5)
    rgb = rgb * (1 + 0.4 * ((gx * lx + gy * ly) * se ** 1.5)[..., None])

    # Glossy sheen across the plastic and a little grain.
    sheen = np.exp(-((x * 0.55 + y - h * 0.18) / (h * 0.22)) ** 2) * 0.07
    rgb += sheen[..., None]
    rgb += (RNG.random((h, w, 1)) - 0.5) * 0.014

    plate = _cov(body_d) * np.clip(hole_d + 0.5, 0, 1)
    depth = np.clip(-hole_d, 0, None)
    shadow = (np.clip(1 - depth / (hole_r * 0.5), 0, 1) ** 2
              * (0.45 + 0.4 * np.clip(-ny, 0, 1)) * (hole_d < 0.5) * 0.8)
    alpha = plate + shadow * (1 - plate)
    rgb = rgb * (plate / np.maximum(alpha, 1e-4))[..., None]
    return to_surface(rgb, alpha)


def disc(radius, base, light, dark):
    """A glossy plastic disc with a raised rim and a recessed face."""
    size = int(2 * radius + 4)
    c = size / 2
    x, y = _grid(size, size)
    dx, dy = x - c, y - c
    d = np.maximum(np.hypot(dx, dy), 1e-3)
    nx, ny = dx / d, dy / d
    rn = d / radius
    lx, ly = LIGHT

    g = np.clip(0.5 - 0.5 * (dx * 0.45 + dy * 0.89) / radius, 0, 1)
    rgb = (_rgb(base) * (1 - g * 0.5)[..., None]
           + _rgb(light) * (g * 0.5)[..., None])
    rim = (nx * lx + ny * ly) * _smooth(0.78, 1.0, rn)
    wall = -(nx * lx + ny * ly) * np.exp(-((rn - 0.67) / 0.04) ** 2)
    ridges = 0.03 * np.sin(rn * radius * 1.9) * ((rn > 0.74) & (rn < 0.96))
    shade = (0.55 * rim + 0.4 * wall + ridges)[..., None]
    rgb = np.where(shade > 0, rgb + (1 - rgb) * shade * 0.55,
                   rgb * (1 + shade))
    rgb *= np.where(rn < 0.64, 0.93, 1.0)[..., None]
    edge = _smooth(0.92, 1.0, rn)[..., None]
    rgb = rgb * (1 - edge * 0.55) + _rgb(dark) * edge * 0.55
    spec = np.exp(-(((x - (c - 0.36 * radius)) / (0.32 * radius)) ** 2
                    + ((y - (c - 0.44 * radius)) / (0.17 * radius)) ** 2))
    rgb += (spec * 0.5)[..., None]
    return to_surface(rgb, _cov(d - radius))


def glow(radius, color):
    """A soft additive glow (blit with BLEND_ADD)."""
    size = int(radius * 2)
    x, y = _grid(size, size)
    d = np.hypot(x - radius, y - radius) / radius
    a = np.exp(-(d * 2.2) ** 2) * (d < 1)
    return to_surface(_rgb(color) * a[..., None])


def soft_shadow(radius, strength=0.45):
    """A blurred round shadow."""
    size = int(radius * 2.6)
    x, y = _grid(size, size)
    d = np.hypot(x - size / 2, y - size / 2) / radius
    a = np.exp(-(d * 1.15) ** 4) * strength
    return to_surface(np.zeros((size, size, 3), np.float32), a)


def panel(w, h, radius, fill, border=None, border_w=1.5):
    """A rounded rectangle with an optional hairline border."""
    x, y = _grid(w, h)
    qx = np.abs(x - w / 2) - (w / 2 - radius)
    qy = np.abs(y - h / 2) - (h / 2 - radius)
    d = (np.hypot(np.maximum(qx, 0), np.maximum(qy, 0))
         + np.minimum(np.maximum(qx, qy), 0) - radius)
    alpha = _cov(d) * (fill[3] / 255 if len(fill) > 3 else 1.0)
    rgb = np.broadcast_to(_rgb(fill), (h, w, 3)).copy()
    if border is not None:
        ring = _cov(np.abs(d + border_w / 2) - border_w / 2)
        ba = ring * (border[3] / 255 if len(border) > 3 else 1.0)
        out_a = ba + alpha * (1 - ba)
        rgb = ((_rgb(border) * ba[..., None]
                + rgb * (alpha * (1 - ba))[..., None])
               / np.maximum(out_a, 1e-4)[..., None])
        alpha = out_a
    return to_surface(rgb, alpha)
