"""Chemical formula parsing, molar mass, and integer equation balancing."""

from __future__ import annotations

import math
import re
from collections import Counter
from fractions import Fraction

import sympy

# Standard atomic weights in g/mol. The common school elements are included; an
# unknown symbol is rejected instead of guessed.
ATOMIC_MASSES: dict[str, float] = {
    "H": 1.008,
    "He": 4.0026,
    "Li": 6.94,
    "Be": 9.0122,
    "B": 10.81,
    "C": 12.011,
    "N": 14.007,
    "O": 15.999,
    "F": 18.998,
    "Ne": 20.180,
    "Na": 22.990,
    "Mg": 24.305,
    "Al": 26.982,
    "Si": 28.085,
    "P": 30.974,
    "S": 32.06,
    "Cl": 35.45,
    "Ar": 39.948,
    "K": 39.098,
    "Ca": 40.078,
    "Sc": 44.956,
    "Ti": 47.867,
    "V": 50.942,
    "Cr": 51.996,
    "Mn": 54.938,
    "Fe": 55.845,
    "Co": 58.933,
    "Ni": 58.693,
    "Cu": 63.546,
    "Zn": 65.38,
    "Ga": 69.723,
    "Ge": 72.630,
    "As": 74.922,
    "Se": 78.971,
    "Br": 79.904,
    "Kr": 83.798,
    "Rb": 85.468,
    "Sr": 87.62,
    "Y": 88.906,
    "Zr": 91.224,
    "Nb": 92.906,
    "Mo": 95.95,
    "Tc": 98.0,
    "Ru": 101.07,
    "Rh": 102.91,
    "Pd": 106.42,
    "Ag": 107.87,
    "Cd": 112.41,
    "In": 114.82,
    "Sn": 118.71,
    "Sb": 121.76,
    "Te": 127.60,
    "I": 126.90,
    "Xe": 131.29,
    "Cs": 132.91,
    "Ba": 137.33,
    "La": 138.91,
    "Ce": 140.12,
    "Pr": 140.91,
    "Nd": 144.24,
    "Pm": 145.0,
    "Sm": 150.36,
    "Eu": 151.96,
    "Gd": 157.25,
    "Tb": 158.93,
    "Dy": 162.50,
    "Ho": 164.93,
    "Er": 167.26,
    "Tm": 168.93,
    "Yb": 173.05,
    "Lu": 174.97,
    "Hf": 178.49,
    "Ta": 180.95,
    "W": 183.84,
    "Re": 186.21,
    "Os": 190.23,
    "Ir": 192.22,
    "Pt": 195.08,
    "Au": 196.97,
    "Hg": 200.59,
    "Tl": 204.38,
    "Pb": 207.2,
    "Bi": 208.98,
    "Po": 209.0,
    "At": 210.0,
    "Rn": 222.0,
    "Fr": 223.0,
    "Ra": 226.0,
    "Ac": 227.0,
    "Th": 232.04,
    "Pa": 231.04,
    "U": 238.03,
    "Np": 237.0,
    "Pu": 244.0,
    "Am": 243.0,
    "Cm": 247.0,
    "Bk": 247.0,
    "Cf": 251.0,
    "Es": 252.0,
    "Fm": 257.0,
    "Md": 258.0,
    "No": 259.0,
    "Lr": 262.0,
    "Rf": 267.0,
    "Db": 268.0,
    "Sg": 269.0,
    "Bh": 270.0,
    "Hs": 269.0,
    "Mt": 278.0,
    "Ds": 281.0,
    "Rg": 282.0,
    "Cn": 285.0,
    "Nh": 286.0,
    "Fl": 289.0,
    "Mc": 290.0,
    "Lv": 293.0,
    "Ts": 294.0,
    "Og": 294.0,
}

MAX_FORMULA_LENGTH = 80
MAX_ATOM_COUNT = 1000
MAX_EQUATION_SPECIES = 8
_ARROW = re.compile(r"\s*(?:->|→|⇒|=)\s*")


class FormulaError(ValueError):
    """A chemical formula or equation cannot be interpreted safely."""


def _parse_count(formula: str, index: int) -> tuple[int, int]:
    start = index
    while index < len(formula) and formula[index].isdigit():
        index += 1
    if start == index:
        return 1, index
    value = int(formula[start:index])
    if value <= 0 or value > MAX_ATOM_COUNT:
        raise FormulaError("An atom count in the formula is outside the allowed range.")
    return value, index


def parse_formula(formula: str) -> dict[str, int]:
    """Parse a formula with nested parentheses into element counts."""

    value = formula.strip().replace(" ", "")
    if not value:
        raise FormulaError("Enter a chemical formula.")
    if len(value) > MAX_FORMULA_LENGTH:
        raise FormulaError("That chemical formula is too long to process safely.")

    index = 0

    def parse_group() -> dict[str, int]:
        nonlocal index
        counts: Counter[str] = Counter()
        while index < len(value):
            character = value[index]
            if character == "(":
                index += 1
                inner = parse_group()
                if index >= len(value) or value[index] != ")":
                    raise FormulaError("A closing parenthesis is missing in the formula.")
                index += 1
                multiplier, index = _parse_count(value, index)
                for element, count in inner.items():
                    counts[element] += count * multiplier
                continue
            if character == ")":
                break
            if not character.isupper():
                raise FormulaError(f"Unexpected character {character!r} in the chemical formula.")
            symbol = character
            index += 1
            while index < len(value) and value[index].islower():
                symbol += value[index]
                index += 1
            if symbol not in ATOMIC_MASSES:
                raise FormulaError(
                    f"The element symbol {symbol!r} is not in SOLVEX's periodic table."
                )
            count, index = _parse_count(value, index)
            counts[symbol] += count
        return dict(counts)

    counts = parse_group()
    if index != len(value):
        raise FormulaError("The chemical formula contains an unmatched parenthesis.")
    if not counts:
        raise FormulaError("That chemical formula has no elements.")
    return counts


def molar_mass(formula: str) -> float:
    counts = parse_formula(formula)
    return sum(ATOMIC_MASSES[element] * count for element, count in counts.items())


def formula_mass_breakdown(formula: str) -> list[tuple[str, int, float]]:
    counts = parse_formula(formula)
    return [
        (element, count, ATOMIC_MASSES[element] * count)
        for element, count in sorted(counts.items())
    ]


def split_equation(text: str) -> tuple[list[str], list[str]]:
    if not text.strip():
        raise FormulaError("Enter a chemical equation.")
    parts = _ARROW.split(text, maxsplit=1)
    if len(parts) != 2:
        raise FormulaError("Use an arrow (->) between the reactants and products.")
    reactants = [part.strip() for part in parts[0].split("+") if part.strip()]
    products = [part.strip() for part in parts[1].split("+") if part.strip()]
    if not reactants or not products:
        raise FormulaError("Both sides of the chemical equation need a substance.")
    if len(reactants) + len(products) > MAX_EQUATION_SPECIES:
        raise FormulaError(f"Equations are limited to {MAX_EQUATION_SPECIES} chemical species.")
    for species in [*reactants, *products]:
        parse_formula(species)
    return reactants, products


def _integer_solution(vector: sympy.Matrix) -> list[int] | None:
    fractions = [Fraction(int(value.p), int(value.q)) for value in vector]
    common_denominator = 1
    for value in fractions:
        common_denominator = math.lcm(common_denominator, value.denominator)
    integers = [int(value * common_denominator) for value in fractions]
    if all(value <= 0 for value in integers):
        integers = [-value for value in integers]
    if any(value <= 0 for value in integers):
        return None
    divisor = 0
    for value in integers:
        divisor = math.gcd(divisor, int(value))
    if divisor > 1:
        integers = [value // divisor for value in integers]
    return integers


def balance_equation(text: str) -> tuple[list[str], list[str], list[int]]:
    """Return the species and smallest positive integer coefficients."""

    reactants, products = split_equation(text)
    species = [*reactants, *products]
    element_counts = [parse_formula(species_formula) for species_formula in species]
    elements = sorted({element for counts in element_counts for element in counts})

    rows: list[list[int]] = []
    for element in elements:
        row: list[int] = []
        for index, counts in enumerate(element_counts):
            count = counts.get(element, 0)
            row.append(count if index < len(reactants) else -count)
        rows.append(row)

    matrix = sympy.Matrix(rows)
    basis = matrix.nullspace()
    if not basis:
        raise FormulaError("This equation has no non-zero balancing coefficients.")
    for vector in basis:
        coefficients = _integer_solution(vector)
        if coefficients is not None:
            return reactants, products, coefficients
    raise FormulaError("SOLVEX could not find a balancing with positive whole-number coefficients.")


def format_balanced_equation(
    reactants: list[str], products: list[str], coefficients: list[int]
) -> str:
    split = len(reactants)

    def side(parts: list[str], values: list[int]) -> str:
        rendered = []
        for formula, coefficient in zip(parts, values, strict=True):
            rendered.append(formula if coefficient == 1 else f"{coefficient}{formula}")
        return " + ".join(rendered)

    return f"{side(reactants, coefficients[:split])} -> {side(products, coefficients[split:])}"


def atom_totals(
    reactants: list[str], products: list[str], coefficients: list[int]
) -> tuple[dict[str, int], dict[str, int]]:
    left: Counter[str] = Counter()
    right: Counter[str] = Counter()
    split = len(reactants)
    for formula, coefficient in zip(reactants, coefficients[:split], strict=True):
        for element, count in parse_formula(formula).items():
            left[element] += count * coefficient
    for formula, coefficient in zip(products, coefficients[split:], strict=True):
        for element, count in parse_formula(formula).items():
            right[element] += count * coefficient
    return dict(left), dict(right)
