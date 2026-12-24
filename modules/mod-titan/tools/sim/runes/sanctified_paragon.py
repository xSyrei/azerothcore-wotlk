"""Rune of the Sanctified Paragon (22), its healer line: hps + aps on the Healer (a Holy Paladin: Beacon of Light on
the tank, Holy Shock on cooldown, Holy Light). The model, its options and approximations: _paragon.py (shared with
the tank line, sanctified_paragon_tank.py). The baseline: the same kit, no rune (Consecration not cast). Bulwark of
the Paragon is the tank's Manifestation: it heals nothing here (scored in the tank line).

Before the three choices it was scored as a damage rune on Dixecups (its 15 Extended Options; see git history).
"""

from runes import _paragon as M

RUNE, NAME, ROLE, PROFILE = 22, 'Sanctified Paragon', 'heal', 'healer'
SLOTS = M.SLOTS


def simulate(sim, picks):
    M.simulate(sim, picks, 'heal')
