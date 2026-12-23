"""Arah dan letak dunia film pembuka. a = maju ke arah matahari dan laut, b = ke kanan, z = tinggi."""

import math

import numpy as np

FPS = 24
AZ = math.radians(28)
MAJU, KANAN = np.array([math.sin(AZ), math.cos(AZ)]), np.array([math.cos(AZ), -math.sin(AZ)])
DEK = -30.8  # tinggi lantai dermaga
POS = (526.0, -40.0)  # tempat empat tokoh berdiri


def dunia(a, b, z):
    a, b, z = np.broadcast_arrays(np.asarray(a, float), b, z)
    return np.stack([a * MAJU[0] + b * KANAN[0], a * MAJU[1] + b * KANAN[1], z], -1)
