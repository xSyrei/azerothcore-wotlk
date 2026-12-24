"""Rune of the Sanctified Paragon (22), its tank line: the share of maximum health a second kept off the Hero on
Dixecups, tanking the pack in melee (auto attacks; the kit's own mitigation left out of both runs, as every tank
module). The model, its options and approximations: _paragon.py (shared with the healer line, sanctified_paragon.py).
The baseline: Consecration on cooldown, no rune. Its name differs from the healer line's (results are keyed by rune
and name); the plan has no marker for it (plan_to_server.py lists it as missing).
"""

from runes import _paragon as M

RUNE, NAME, ROLE, PROFILE = 22, 'Sanctified Paragon (tank)', 'tank', 'dixecups'
SLOTS = M.SLOTS


def simulate(sim, picks):
    M.simulate(sim, picks, 'tank')
