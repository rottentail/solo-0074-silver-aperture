import numpy as np


def film(width, height):
    x, y = np.meshgrid(np.linspace(0, 1, width), np.linspace(0, 1, height))
    sky = 0.70 - 0.22 * y
    cloud = np.sin(x * 17 + np.sin(x * 7 + y * 15)) * np.exp(-((y - 0.26) * 11) ** 2)
    ridge = 0.47 - 0.14 * np.sin(x * 6.4) - 0.07 * np.sin(x * 23) - 0.024 * np.sin(x * 47)
    rock = 0.34 + 0.11 * np.sin(x * 12 + y * 12) + 0.035 * np.sin(x * 180 - y * 83)
    waterline = 0.70 + 0.025 * np.sin(x * 11)
    water = 0.19 + 0.11 * (1 - y) + 0.021 * np.sin(y * 390 + np.cos(x * 14) * 2.8)
    subject = np.where(y < ridge, sky + cloud * 0.046, np.where(y < waterline, rock, water))
    light = ((x - 0.70) ** 2 + (y - 0.20) ** 2) < 0.037 ** 2
    subject[light] = 0.83
    inset = (x > 0.035) & (x < 0.965) & (y > 0.094) & (y < 0.906)
    perforations = ((y < 0.061) | (y > 0.939)) & (x > 0.02) & (x < 0.98) & ((x * 22) % 1 < 0.38)
    grain = np.random.default_rng(743).normal(0, 0.007, x.shape)
    return np.where(inset, subject + grain, np.where(perforations, 0.87, 0.012)), x, y


def acquisition_planes(width=768, height=480):
    subject, x, y = film(width, height)
    dark = 700 + 220 * x + 85 * np.sin(y * 43)
    lamp = 51000 * (0.95 - 1.10 * ((x - 0.47) ** 2 + (y - 0.48) ** 2))
    lamp -= 21500 * np.exp(-((x - 0.72) / 0.075) ** 2 - ((y - 0.38) / 0.18) ** 2)
    measured = dark + lamp * subject
    flat = dark + lamp
    alternate = flat + 4800 * np.sin(x * 5.3 + y * 2.1)
    spot = ((x - 0.30) ** 2 + (y - 0.35) ** 2) < 0.008 ** 2
    faint = (abs(x - 0.86) < 0.003) & (y > 0.59) & (y < 0.74)
    flat[spot], alternate[spot] = 65535, 65535
    flat[faint] = dark[faint] + 82
    measured[(abs(x - 0.53) < 0.0014) & (abs(y - 0.49) < 0.028)] = 65535
    return [np.clip(np.rint(plane), 0, 65535).astype(np.uint16) for plane in (measured, dark, flat, alternate)]
