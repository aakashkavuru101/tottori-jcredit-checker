"""Yearly CO2 absorption of a managed stand, FO-001 equations 3 and 4."""

from jcredit.rules import load_rules


def yearly_absorption(species: str, age: int, measured_ha: float, growth_m3_per_ha: float,
                      rulebook: str = "monitoring_v3.10") -> float:
    """Return above-ground plus below-ground absorption in t-CO2 per year."""
    rules = load_rules(rulebook)
    if species not in rules["species"]:
        raise ValueError(f"No coefficients recorded for {species}")
    c = rules["species"][species]
    bef = c["bef_young"] if age <= rules["bef_young_max_age"] else c["bef_old"]
    above = measured_ha * rules["area_factor"] * growth_m3_per_ha * c["d"] * bef * c["cf"] * 44 / 12
    return above * (1 + c["r"])
