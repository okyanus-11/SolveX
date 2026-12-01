"""Constrained parsing and SI conversion for the physics engine."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

_TARGET = re.compile(r"^(?P<target>[a-z][a-z ]*?)\s+given\s+(?P<givens>.+)$", re.IGNORECASE)
_GIVEN = re.compile(
    r"^(?P<name>[a-z][a-z ]*?)\s*=\s*"
    r"(?P<value>[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)\s*"
    r"(?P<unit>[A-Za-zΩ²³/^0-9]+)?$",
    re.IGNORECASE,
)

_TARGET_UNITS = {
    "speed": "m/s",
    "velocity": "m/s",
    "acceleration": "m/s^2",
    "force": "N",
    "weight": "N",
    "work": "J",
    "power": "W",
    "density": "kg/m^3",
    "voltage": "V",
    "kinetic energy": "J",
    "potential energy": "J",
    "momentum": "kg m/s",
    "pressure": "Pa",
}

_REQUIRED = {
    "speed": ("distance", "time"),
    "velocity": ("distance", "time"),
    "acceleration": ("initial_velocity", "final_velocity", "time"),
    "force": ("mass", "acceleration"),
    "weight": ("mass", "gravity"),
    "work": ("force", "distance"),
    "power": ("work", "time"),
    "density": ("mass", "volume"),
    "voltage": ("current", "resistance"),
    "kinetic energy": ("mass", "velocity"),
    "potential energy": ("mass", "gravity", "height"),
    "momentum": ("mass", "velocity"),
    "pressure": ("force", "area"),
}

_ALIASES = {
    "distance": "distance",
    "d": "distance",
    "time": "time",
    "t": "time",
    "mass": "mass",
    "m": "mass",
    "acceleration": "acceleration",
    "a": "acceleration",
    "initial velocity": "initial_velocity",
    "initial speed": "initial_velocity",
    "u": "initial_velocity",
    "final velocity": "final_velocity",
    "final speed": "final_velocity",
    "velocity": "velocity",
    "speed": "velocity",
    "v": "final_velocity",
    "force": "force",
    "f": "force",
    "work": "work",
    "w": "work",
    "power": "power",
    "p": "power",
    "density": "density",
    "rho": "density",
    "volume": "volume",
    "voltage": "voltage",
    "potential difference": "voltage",
    "current": "current",
    "i": "current",
    "resistance": "resistance",
    "r": "resistance",
    "kinetic energy": "kinetic_energy",
    "potential energy": "potential_energy",
    "momentum": "momentum",
    "pressure": "pressure",
    "area": "area",
    "height": "height",
    "h": "height",
    "gravity": "gravity",
    "gravitational acceleration": "gravity",
    "g": "gravity",
}

_DIMENSIONS = {
    "distance": "length",
    "height": "length",
    "time": "time",
    "mass": "mass",
    "acceleration": "acceleration",
    "initial_velocity": "velocity",
    "final_velocity": "velocity",
    "velocity": "velocity",
    "force": "force",
    "work": "energy",
    "power": "power",
    "density": "density",
    "volume": "volume",
    "voltage": "voltage",
    "current": "current",
    "resistance": "resistance",
    "gravity": "acceleration",
    "area": "area",
}

# unit -> (dimension, factor to SI)
_UNITS: dict[str, tuple[str, float]] = {
    "m": ("length", 1.0),
    "cm": ("length", 0.01),
    "mm": ("length", 0.001),
    "km": ("length", 1000.0),
    "s": ("time", 1.0),
    "min": ("time", 60.0),
    "h": ("time", 3600.0),
    "kg": ("mass", 1.0),
    "g": ("mass", 0.001),
    "m/s": ("velocity", 1.0),
    "km/h": ("velocity", 1.0 / 3.6),
    "m/s^2": ("acceleration", 1.0),
    "m/s2": ("acceleration", 1.0),
    "n": ("force", 1.0),
    "kn": ("force", 1000.0),
    "j": ("energy", 1.0),
    "kj": ("energy", 1000.0),
    "w": ("power", 1.0),
    "kw": ("power", 1000.0),
    "kg/m^3": ("density", 1.0),
    "m^3": ("volume", 1.0),
    "cm^3": ("volume", 1e-6),
    "l": ("volume", 0.001),
    "v": ("voltage", 1.0),
    "mv": ("voltage", 0.001),
    "a": ("current", 1.0),
    "ma": ("current", 0.001),
    "ohm": ("resistance", 1.0),
    "ω": ("resistance", 1.0),
    "kohm": ("resistance", 1000.0),
    "m^2": ("area", 1.0),
    "cm^2": ("area", 1e-4),
    "pa": ("pressure", 1.0),
}

_GRAVITY_DEFAULT = 9.81


class PhysicsError(ValueError):
    """The physics request is outside the supported constrained syntax."""


@dataclass(frozen=True, slots=True)
class PhysicsRequest:
    target: str
    result_unit: str
    values: dict[str, float] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)


def _normalize_unit(unit: str | None) -> str:
    if not unit:
        raise PhysicsError("Each given quantity needs a unit, for example 10 kg or 5 m/s.")
    return (
        unit.strip().lower().replace("²", "^2").replace("³", "^3").replace("·", "").replace(" ", "")
    )


def _convert(value: float, unit: str, expected_dimension: str) -> tuple[float, str]:
    normalized = _normalize_unit(unit)
    if normalized not in _UNITS:
        raise PhysicsError(f"The unit '{unit}' is not supported yet.")
    dimension, factor = _UNITS[normalized]
    if dimension != expected_dimension:
        raise PhysicsError(
            f"The unit '{unit}' does not measure {expected_dimension}. Check the quantity."
        )
    return value * factor, normalized


def parse_request(text: str) -> PhysicsRequest:
    """Parse ``<target> given <name> = <value> <unit>, ...`` into SI values."""

    match = _TARGET.match(text.strip())
    if not match:
        raise PhysicsError("Use the form: find <quantity> given <name> = <value> <unit>, ...")
    target = re.sub(r"\s+", " ", match.group("target").strip().lower())
    if target not in _REQUIRED:
        raise PhysicsError(
            "This target quantity is not supported yet. Try speed, acceleration, force, "
            "weight, work, power, density, voltage, kinetic energy, potential energy, "
            "momentum, or pressure."
        )

    raw_givens = [part.strip() for part in re.split(r"[,;]", match.group("givens")) if part.strip()]
    values: dict[str, float] = {}
    notes: list[str] = []
    for raw in raw_givens:
        given = _GIVEN.match(raw)
        if not given:
            raise PhysicsError(f"'{raw}' is not a recognized given. Use name = value unit.")
        name = re.sub(r"\s+", " ", given.group("name").strip().lower())
        key = _ALIASES.get(name)
        if key is None:
            raise PhysicsError(f"The quantity '{name}' is not recognized yet.")
        if key in values:
            raise PhysicsError(f"The quantity '{name}' was given more than once.")
        dimension = _DIMENSIONS[key]
        converted, normalized_unit = _convert(
            float(given.group("value")), given.group("unit") or "", dimension
        )
        if not math.isfinite(converted):
            raise PhysicsError("A given value is not finite.")
        values[key] = converted
        si_units = {
            "m",
            "s",
            "kg",
            "n",
            "j",
            "w",
            "m/s",
            "m/s^2",
            "kg/m^3",
            "v",
            "a",
            "ohm",
            "m^3",
            "m^2",
            "pa",
        }
        if normalized_unit not in si_units:
            notes.append(f"Converted {raw} to SI units.")

    if target in ("weight", "potential energy") and "gravity" not in values:
        values["gravity"] = _GRAVITY_DEFAULT
        notes.append("Gravity was not supplied; 9.81 m/s^2 was used.")

    missing = [name for name in _REQUIRED[target] if name not in values]
    if missing:
        raise PhysicsError(
            "Missing given value(s): " + ", ".join(name.replace("_", " ") for name in missing)
        )
    return PhysicsRequest(
        target=target,
        result_unit=_TARGET_UNITS[target],
        values=values,
        notes=notes,
    )
