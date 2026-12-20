"""
Deterministic Engineering Formulas for U.S. Trade Licensing Exams.

Zero-dependency Python standard library implementation covering:
1. Industrial Ammonia Refrigeration (R-717 · RETA CARO / CIRO)
   - ASHRAE saturated ammonia P-T table interpolation (-40 F to +120 F)
   - Suction superheat calculator with < 5 F wet compression / liquid slugging alarm
   - Liquid subcooling calculator with flash-gas warning
   - PSIG -> PSIA absolute compression ratio with explicit direct-PSIG exam trap detector
2. ASME Steam & Hot Water Boiler Engineering (NJ Black Seal / MN / MA)
   - Hydrostatic water column head (0.433 psi/ft & 2.31 ft/psi)
   - Boiler Horsepower BHP (34.5 lb/hr steam & 33,475 BTU/hr)
   - Safety valve blowdown percentage: (Set - Reseat) / Set * 100
   - ASME bottom blowdown valve sequence validator ("Quick-Open First, Slow-Close First")
     with real-time water hammer alarm on improper sequencing
3. NYC FDNY Certificate of Fitness Rules (F-01 / S-95 / F-60 / G-60)
   - F-01 50,000 sq ft ceiling fire guard staffing calculator
   - F-60 / G-60 35-ft hot work combustible clearance evaluator
   - G-60 15 psig acetylene maximum pressure evaluator
   - F-01 White / Blue FDC out-of-service disc & Red valve tag reference lookup

Disclaimer: Independent educational reference by SafetyCodePrep (https://safetycodeprep.com).
Not affiliated with NYC FDNY, NJ DOL, MN DLI, MA DFS, ASME, or RETA.
License: MIT (Copyright 2026 bianhai-111 / SafetyCodePrep)
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any, Sequence

# --- Standard Engineering Constants ---
STANDARD_ATM_PSI = 14.7  # Exam-standard sea-level atmospheric pressure (PSIA = PSIG + 14.7)
IN_HG_PER_PSI = 2.036  # Vacuum conversion: in. Hg vac = (atm_psi - psia) * 2.036
WET_COMPRESSION_MIN_SUPERHEAT_F = 5.0  # Alarm threshold below 5 F suction superheat

WATER_PSI_PER_FOOT = 0.433  # ASME exam standard hydrostatic pressure per vertical foot
WATER_FEET_PER_PSI = 2.31  # ASME exam standard head height in feet per 1 psi
BHP_STEAM_LB_PER_HR = 34.5  # 1 Boiler Horsepower = 34.5 lb/hr water evaporated from & at 212 F
BHP_BTU_PER_HR = 33475.0  # 1 Boiler Horsepower = 33,475 BTU/hr

FDNY_FIRE_GUARD_AREA_SQ_FT = 50000.0
FDNY_HOT_WORK_CLEARANCE_FT = 35.0
FDNY_ACETYLENE_MAX_PSIG = 15.0

# ASHRAE R-717 (Anhydrous Ammonia) Saturated Temperature (F) -> Absolute Pressure (PSIA)
# Key saturation anchor points from -40 F to +120 F (strictly monotonic).
R717_SATURATION_TABLE: tuple[tuple[float, float], ...] = (
    (-40.0, 10.41),
    (-35.0, 12.05),
    (-30.0, 13.90),
    (-28.0, 14.70),  # Normal Boiling Point at 0.0 psig (14.7 psia)
    (-20.0, 18.30),
    (-10.0, 23.74),
    (0.0, 30.42),
    (10.0, 38.51),
    (20.0, 48.21),
    (30.0, 59.74),
    (32.0, 62.29),
    (40.0, 73.32),
    (50.0, 89.19),
    (60.0, 107.60),
    (70.0, 128.80),
    (80.0, 153.00),
    (86.0, 169.20),  # Standard ASHRAE condensing rating temperature
    (90.0, 180.60),
    (100.0, 211.90),
    (110.0, 247.00),
    (120.0, 286.40),
)

ASME_CORRECT_BLOWDOWN_SEQUENCE: tuple[str, ...] = (
    "open_quick",
    "open_slow",
    "close_slow",
    "close_quick",
)

FDNY_IMPAIRMENT_TAGS: dict[str, dict[str, str]] = {
    "complete_outage": {
        "marker": "White FDC Disc",
        "color": "White",
        "location": "Fire Department Connection (FDC) on building exterior",
        "meaning": "ENTIRE sprinkler or standpipe fire protection system is completely out of service.",
        "code_reference": "NYC Fire Code Section 901.7",
    },
    "partial_outage": {
        "marker": "Blue FDC Disc",
        "color": "Blue",
        "location": "Fire Department Connection (FDC) on building exterior",
        "meaning": "PARTIAL fire protection system outage (part of the building remains protected).",
        "code_reference": "NYC Fire Code Section 901.7",
    },
    "valve_tag": {
        "marker": "Red Impairment Tag",
        "color": "Red",
        "location": "Main control valve and affected sectional/riser control valves",
        "meaning": "Identifies closed or out-of-service fire protection control valves during impairment.",
        "code_reference": "NYC Fire Code Section 901.7",
    },
}


def _round(value: float, digits: int = 2) -> float:
    return round(float(value), digits)


# ==============================================================================
# 1. R-717 ANHYDROUS AMMONIA (RETA CARO / CIRO)
# ==============================================================================


def r717_sat_pressure(temp_f: float, atm_psi: float = STANDARD_ATM_PSI) -> dict[str, Any]:
    """Interpolate R-717 saturated pressure (PSIA, PSIG, and in. Hg vac) from temperature (-40 F to +120 F)."""
    min_t, _ = R717_SATURATION_TABLE[0]
    max_t, _ = R717_SATURATION_TABLE[-1]
    if temp_f < min_t or temp_f > max_t:
        raise ValueError(
            f"Temperature {temp_f} F is out of supported ASHRAE R-717 range ({min_t} F to {max_t} F)."
        )

    psia = R717_SATURATION_TABLE[-1][1]
    for i in range(len(R717_SATURATION_TABLE) - 1):
        t0, p0 = R717_SATURATION_TABLE[i]
        t1, p1 = R717_SATURATION_TABLE[i + 1]
        if t0 <= temp_f <= t1:
            fraction = (temp_f - t0) / (t1 - t0) if t1 != t0 else 0.0
            psia = p0 + fraction * (p1 - p0)
            break

    psig = psia - atm_psi
    is_vacuum = psia < atm_psi
    in_hg_vac = (atm_psi - psia) * IN_HG_PER_PSI if is_vacuum else 0.0

    return {
        "temp_f": _round(temp_f, 2),
        "psia": _round(psia, 2),
        "psig": _round(psig, 2),
        "in_hg_vac": _round(in_hg_vac, 2),
        "is_vacuum": is_vacuum,
    }


def r717_sat_temp(
    pressure: float,
    unit: str = "psig",
    atm_psi: float = STANDARD_ATM_PSI,
) -> dict[str, Any]:
    """Interpolate R-717 saturation temperature (F) from pressure in 'psig', 'psia', or 'in_hg_vac'."""
    normalized_unit = unit.strip().lower()
    if normalized_unit == "psig":
        psia = pressure + atm_psi
    elif normalized_unit == "psia":
        psia = pressure
    elif normalized_unit == "in_hg_vac":
        if pressure < 0:
            raise ValueError("Vacuum in inches of mercury (in_hg_vac) must be >= 0.")
        psia = atm_psi - (pressure / IN_HG_PER_PSI)
    else:
        raise ValueError("unit must be one of: 'psig', 'psia', 'in_hg_vac'.")

    min_p = R717_SATURATION_TABLE[0][1]
    max_p = R717_SATURATION_TABLE[-1][1]
    if psia < min_p or psia > max_p:
        raise ValueError(
            f"Pressure {psia:.2f} psia is out of supported ASHRAE R-717 range ({min_p} to {max_p} psia)."
        )

    sat_temp_f = R717_SATURATION_TABLE[-1][0]
    for i in range(len(R717_SATURATION_TABLE) - 1):
        t0, p0 = R717_SATURATION_TABLE[i]
        t1, p1 = R717_SATURATION_TABLE[i + 1]
        if p0 <= psia <= p1:
            fraction = (psia - p0) / (p1 - p0) if p1 != p0 else 0.0
            sat_temp_f = t0 + fraction * (t1 - t0)
            break

    psig = psia - atm_psi
    is_vacuum = psia < atm_psi
    in_hg_vac = (atm_psi - psia) * IN_HG_PER_PSI if is_vacuum else 0.0

    return {
        "sat_temp_f": _round(sat_temp_f, 2),
        "psia": _round(psia, 2),
        "psig": _round(psig, 2),
        "in_hg_vac": _round(in_hg_vac, 2),
        "is_vacuum": is_vacuum,
    }


def r717_suction_superheat(
    suction_pressure_psig: float,
    actual_suction_temp_f: float,
    atm_psi: float = STANDARD_ATM_PSI,
) -> dict[str, Any]:
    """
    Calculate R-717 suction superheat (Actual Suction Temp - Saturation Temp).
    Triggers wet_compression_alarm=True whenever superheat < 5.0 F.
    """
    sat = r717_sat_temp(suction_pressure_psig, unit="psig", atm_psi=atm_psi)
    sat_temp_f = sat["sat_temp_f"]
    superheat_f = actual_suction_temp_f - sat_temp_f
    wet_alarm = superheat_f < WET_COMPRESSION_MIN_SUPERHEAT_F

    if wet_alarm:
        status = "WET_COMPRESSION_ALARM"
        advisory = (
            f"CRITICAL: Suction superheat is {superheat_f:.2f} F (< 5.0 F threshold). "
            "High risk of wet compression / liquid slugging damaging compressor valves, pistons, or rotors."
        )
    elif superheat_f > 25.0:
        status = "HIGH_SUPERHEAT_WARNING"
        advisory = (
            f"Superheat is {superheat_f:.2f} F (> 25.0 F). Safe from liquid slugging, "
            "but elevated discharge temperatures and reduced compressor capacity may occur."
        )
    else:
        status = "NORMAL"
        advisory = (
            f"Safe operating suction superheat ({superheat_f:.2f} F) with adequate vapor margin above saturation."
        )

    return {
        "suction_pressure_psig": _round(suction_pressure_psig, 2),
        "sat_temp_f": sat_temp_f,
        "actual_suction_temp_f": _round(actual_suction_temp_f, 2),
        "superheat_f": _round(superheat_f, 2),
        "wet_compression_alarm": wet_alarm,
        "status": status,
        "advisory": advisory,
    }


def r717_liquid_subcooling(
    condensing_pressure_psig: float,
    actual_liquid_temp_f: float,
    atm_psi: float = STANDARD_ATM_PSI,
) -> dict[str, Any]:
    """Calculate R-717 liquid subcooling (Condensing Saturation Temp - Actual Liquid Temp)."""
    sat = r717_sat_temp(condensing_pressure_psig, unit="psig", atm_psi=atm_psi)
    sat_temp_f = sat["sat_temp_f"]
    subcooling_f = sat_temp_f - actual_liquid_temp_f
    flash_gas_risk = subcooling_f <= 0.0

    if flash_gas_risk:
        status = "FLASH_GAS_RISK"
        advisory = (
            f"WARNING: Subcooling is {subcooling_f:.2f} F (<= 0 F). "
            "Liquid ammonia is at or above saturation temperature — flash gas may starve expansion devices."
        )
    else:
        status = "SUBCOOLED"
        advisory = f"Liquid is subcooled by {subcooling_f:.2f} F below condensing saturation temperature."

    return {
        "condensing_pressure_psig": _round(condensing_pressure_psig, 2),
        "sat_temp_f": sat_temp_f,
        "actual_liquid_temp_f": _round(actual_liquid_temp_f, 2),
        "subcooling_f": _round(subcooling_f, 2),
        "flash_gas_risk": flash_gas_risk,
        "status": status,
        "advisory": advisory,
    }


def compression_ratio(
    suction_psig: float,
    discharge_psig: float,
    atm_psi: float = STANDARD_ATM_PSI,
) -> dict[str, Any]:
    """
    Calculate true absolute compression ratio: (Discharge PSIG + 14.7) / (Suction PSIG + 14.7).
    Explicitly exposes the common RETA exam trap of dividing raw PSIG values directly.
    """
    suction_psia = suction_psig + atm_psi
    discharge_psia = discharge_psig + atm_psi

    if suction_psia <= 0:
        raise ValueError(f"Absolute suction pressure must be > 0 psia (got {suction_psia:.2f} psia).")
    if discharge_psia <= 0:
        raise ValueError(f"Absolute discharge pressure must be > 0 psia (got {discharge_psia:.2f} psia).")
    if discharge_psia < suction_psia:
        raise ValueError("Discharge pressure cannot be lower than suction pressure.")

    abs_ratio = discharge_psia / suction_psia
    naive_psig_ratio = (discharge_psig / suction_psig) if suction_psig > 0 else None
    trap_error_pct = (
        abs(naive_psig_ratio - abs_ratio) / abs_ratio * 100.0
        if naive_psig_ratio is not None
        else None
    )

    if naive_psig_ratio is not None:
        trap_warning = (
            f"EXAM TRAP GUARD: Never divide raw PSIG ({discharge_psig}/{suction_psig} = {naive_psig_ratio:.2f}:1). "
            f"Convert both pressures to PSIA (+{atm_psi}) first -> true ratio is {abs_ratio:.2f}:1 "
            f"(raw PSIG division is off by {trap_error_pct:.1f}%)."
        )
    else:
        trap_warning = (
            f"EXAM TRAP GUARD: Suction is at/below 0 psig ({suction_psig} psig). "
            f"Raw PSIG division fails or turns negative; PSIA conversion (+{atm_psi}) yields {abs_ratio:.2f}:1."
        )

    return {
        "suction_psig": _round(suction_psig, 2),
        "discharge_psig": _round(discharge_psig, 2),
        "suction_psia": _round(suction_psia, 2),
        "discharge_psia": _round(discharge_psia, 2),
        "absolute_ratio": _round(abs_ratio, 2),
        "naive_psig_ratio": _round(naive_psig_ratio, 2) if naive_psig_ratio is not None else None,
        "trap_error_pct": _round(trap_error_pct, 1) if trap_error_pct is not None else None,
        "psig_trap_warning": trap_warning,
    }


# ==============================================================================
# 2. ASME BOILER ENGINEERING (NJ BLACK SEAL / MN / MA)
# ==============================================================================


def boiler_hydrostatic_psi(height_ft: float) -> float:
    """Convert vertical water column height (feet) to hydrostatic pressure (psi) using 0.433 psi/ft."""
    if height_ft < 0:
        raise ValueError("Water column height cannot be negative.")
    return _round(height_ft * WATER_PSI_PER_FOOT, 3)


def boiler_head_feet(pressure_psi: float) -> float:
    """Convert hydrostatic pressure (psi) to vertical water column height (feet) using 2.31 ft/psi."""
    if pressure_psi < 0:
        raise ValueError("Pressure cannot be negative.")
    return _round(pressure_psi * WATER_FEET_PER_PSI, 3)


def bhp_from_steam(steam_lb_per_hr: float) -> float:
    """Calculate Boiler Horsepower (BHP) from steam evaporation rate (lb/hr / 34.5)."""
    if steam_lb_per_hr < 0:
        raise ValueError("Steam evaporation rate cannot be negative.")
    return _round(steam_lb_per_hr / BHP_STEAM_LB_PER_HR, 2)


def bhp_from_btu(btu_per_hr: float) -> float:
    """Calculate Boiler Horsepower (BHP) from thermal output (BTU/hr / 33,475)."""
    if btu_per_hr < 0:
        raise ValueError("BTU/hr output cannot be negative.")
    return _round(btu_per_hr / BHP_BTU_PER_HR, 2)


def steam_and_btu_from_bhp(bhp: float) -> dict[str, float]:
    """Convert Boiler Horsepower (BHP) into lb/hr steam evaporation and BTU/hr output."""
    if bhp < 0:
        raise ValueError("BHP cannot be negative.")
    return {
        "bhp": _round(bhp, 2),
        "steam_lb_per_hr": _round(bhp * BHP_STEAM_LB_PER_HR, 2),
        "btu_per_hr": _round(bhp * BHP_BTU_PER_HR, 2),
    }


def safety_valve_blowdown_pct(set_pressure_psi: float, reseat_pressure_psi: float) -> dict[str, Any]:
    """
    Calculate ASME safety valve blowdown percentage: ((Set - Reseat) / Set) * 100.
    """
    if set_pressure_psi <= 0:
        raise ValueError("Safety valve set pressure must be > 0 psi.")
    if reseat_pressure_psi < 0 or reseat_pressure_psi > set_pressure_psi:
        raise ValueError("Reseat pressure must be between 0 and set_pressure_psi.")

    blowdown_psi = set_pressure_psi - reseat_pressure_psi
    blowdown_pct = (blowdown_psi / set_pressure_psi) * 100.0
    within_asme_sec_i_typical = 2.0 <= blowdown_pct <= 4.0

    return {
        "set_pressure_psi": _round(set_pressure_psi, 2),
        "reseat_pressure_psi": _round(reseat_pressure_psi, 2),
        "blowdown_psi": _round(blowdown_psi, 2),
        "blowdown_pct": _round(blowdown_pct, 2),
        "within_asme_sec_i_typical_2_to_4_pct": within_asme_sec_i_typical,
    }


def validate_asme_blowdown_sequence(steps: Sequence[str]) -> dict[str, Any]:
    """
    Validate ASME steam boiler bottom blowdown valve sequence.
    Rule: "Quick-Open First, Slow-Close First" ->
      1. open_quick  (valve closest to boiler opens fully first — sealing valve only)
      2. open_slow   (valve farthest from boiler throttles open slowly to start flow)
      3. close_slow  (slow-opening valve closes first to stop flow gently without water hammer)
      4. close_quick (quick-opening valve closes last to seal tight against boiler pressure)

    Triggers water_hammer_alarm=True on hydraulic shock mistakes.
    """
    normalized = [s.strip().lower() for s in steps]
    expected = list(ASME_CORRECT_BLOWDOWN_SEQUENCE)

    if normalized == expected:
        return {
            "valid": True,
            "water_hammer_alarm": False,
            "severity": "SAFE",
            "failed_step_index": None,
            "message": (
                "SAFE ASME SEQUENCE: Quick-Opening valve opened first, Slow-Opening valve throttled flow "
                "and closed first to prevent water hammer, and Quick-Opening valve sealed last."
            ),
            "correct_sequence": expected,
        }

    # Pinpoint exact first deviation
    failed_idx = 0
    for idx in range(max(len(normalized), len(expected))):
        actual_step = normalized[idx] if idx < len(normalized) else None
        expected_step = expected[idx] if idx < len(expected) else None
        if actual_step != expected_step:
            failed_idx = idx
            break

    # Diagnose water hammer scenarios explicitly
    water_hammer = False
    if normalized and normalized[0] == "open_slow":
        water_hammer = True
        msg = (
            "WATER HAMMER ALARM (Step 1): You opened the Slow-Opening valve first. "
            "Snapping the Quick-Opening valve open second exposes blowdown piping to sudden full boiler "
            "differential pressure, causing violent water hammer and seat wire-drawing."
        )
    elif len(normalized) >= 3 and normalized[0] == "open_quick" and normalized[1] == "open_slow" and normalized[2] == "close_quick":
        water_hammer = True
        msg = (
            "CRITICAL WATER HAMMER ALARM (Step 3): Never close the Quick-Opening valve first under full "
            "blowdown velocity! Instant flow cutoff creates a destructive hydraulic pressure spike (water hammer) "
            "that can rupture piping and damage the sealing valve seat. Always close the Slow-Opening valve first."
        )
    elif "close_quick" in normalized and "close_slow" in normalized and normalized.index("close_quick") < normalized.index("close_slow"):
        water_hammer = True
        msg = (
            "WATER HAMMER ALARM: Quick-Opening valve was closed before Slow-Opening valve. "
            "Always follow 'Quick-Open First, Slow-Close First'."
        )
    else:
        actual_label = normalized[failed_idx] if failed_idx < len(normalized) else "<missing step>"
        expected_label = expected[failed_idx] if failed_idx < len(expected) else "<no extra steps>"
        msg = (
            f"INVALID SEQUENCE at Step {failed_idx + 1}: got '{actual_label}', expected '{expected_label}'. "
            "Required ASME order: open_quick -> open_slow -> close_slow -> close_quick."
        )

    return {
        "valid": False,
        "water_hammer_alarm": water_hammer,
        "severity": "WATER_HAMMER_HAZARD" if water_hammer else "SEQUENCE_ERROR",
        "failed_step_index": failed_idx,
        "message": msg,
        "correct_sequence": expected,
    }


# ==============================================================================
# 3. NYC FDNY CERTIFICATE OF FITNESS (F-01 / S-95 / F-60 / G-60)
# ==============================================================================


def fdny_fire_guard_count(affected_sq_ft: float) -> dict[str, Any]:
    """
    Calculate required FDNY F-01 fire guards: 1 guard per 50,000 sq ft (or fraction thereof), rounded up.
    """
    if affected_sq_ft < 0:
        raise ValueError("Affected area cannot be negative.")
    guards = 0 if affected_sq_ft == 0 else math.ceil(affected_sq_ft / FDNY_FIRE_GUARD_AREA_SQ_FT)
    return {
        "affected_sq_ft": _round(affected_sq_ft, 2),
        "fire_guards_required": guards,
        "rule": "NYC Fire Code Section 901.7: 1 F-01 fire guard per 50,000 sq ft (or fraction thereof).",
    }


def fdny_check_hot_work_clearance(
    distance_ft: float,
    combustibles_protected: bool = False,
) -> dict[str, Any]:
    """
    Evaluate NYC Fire Code Ch. 35 35-foot hot work combustible clearance rule (F-60 / G-60).
    """
    if distance_ft < 0:
        raise ValueError("Distance cannot be negative.")
    meets_distance = distance_ft >= FDNY_HOT_WORK_CLEARANCE_FT
    compliant = meets_distance or combustibles_protected
    deficit_ft = max(0.0, FDNY_HOT_WORK_CLEARANCE_FT - distance_ft)

    if meets_distance:
        advisory = (
            f"COMPLIANT: {distance_ft:.1f} ft meets or exceeds the 35-ft NYC Fire Code Ch. 35 clearance. "
            "Maintain a 2-A:20-B:C extinguisher within 30 ft and a minimum 30-minute post-work fire watch."
        )
    elif combustibles_protected:
        advisory = (
            f"CONDITIONALLY COMPLIANT: Distance is {distance_ft:.1f} ft (< 35 ft), but immovable combustibles "
            "are shielded with approved fire-resistant covers/barriers and continuously monitored by an F-60 fire guard."
        )
    else:
        advisory = (
            f"VIOLATION: Combustibles are {distance_ft:.1f} ft away ({deficit_ft:.1f} ft short of the 35-ft rule). "
            "Relocate combustibles >= 35 ft away or install approved fire-resistant shielding before starting hot work."
        )

    return {
        "distance_ft": _round(distance_ft, 2),
        "required_min_ft": FDNY_HOT_WORK_CLEARANCE_FT,
        "combustibles_protected": combustibles_protected,
        "deficit_ft": _round(deficit_ft, 2),
        "compliant": compliant,
        "code_reference": "NYC Fire Code Chapter 35 (F-60 / G-60)",
        "advisory": advisory,
    }


def fdny_check_acetylene_pressure(pressure_psig: float) -> dict[str, Any]:
    """
    Evaluate NYC FDNY G-60 15 psig maximum operating pressure limit for acetylene gas.
    """
    if pressure_psig < 0:
        raise ValueError("Gauge pressure cannot be negative.")
    compliant = pressure_psig <= FDNY_ACETYLENE_MAX_PSIG
    return {
        "pressure_psig": _round(pressure_psig, 2),
        "max_allowed_psig": FDNY_ACETYLENE_MAX_PSIG,
        "compliant": compliant,
        "explosion_hazard": not compliant,
        "code_reference": "NYC Fire Code Chapter 35 / NFPA 51B (G-60)",
        "advisory": (
            f"SAFE: {pressure_psig:.1f} psig is within the 15 psig acetylene limit."
            if compliant
            else f"HAZARD VIOLATION: {pressure_psig:.1f} psig exceeds the 15 psig limit! "
            "Acetylene becomes chemically unstable and can decompose explosively above 15 psig."
        ),
    }


def fdny_impairment_tag_lookup(query: str) -> dict[str, str]:
    """
    Look up FDNY F-01 White/Blue FDC Out-of-Service Discs and Red Valve Tags (NYC FC 901.7).
    Accepts condition keys ('complete_outage', 'partial_outage', 'valve_tag') or colors ('white', 'blue', 'red').
    """
    key = query.strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "complete": "complete_outage",
        "complete_outage": "complete_outage",
        "full": "complete_outage",
        "full_outage": "complete_outage",
        "white": "complete_outage",
        "white_disc": "complete_outage",
        "partial": "partial_outage",
        "partial_outage": "partial_outage",
        "blue": "partial_outage",
        "blue_disc": "partial_outage",
        "valve": "valve_tag",
        "valve_tag": "valve_tag",
        "red": "valve_tag",
        "red_tag": "valve_tag",
    }
    resolved = aliases.get(key)
    if resolved is None:
        raise ValueError(
            f"Unknown impairment lookup {query!r}. Use 'complete_outage'/'white', 'partial_outage'/'blue', or 'valve_tag'/'red'."
        )
    return dict(FDNY_IMPAIRMENT_TAGS[resolved])


def load_official_authorities() -> dict[str, Any]:
    """Load the curated 2026 official .gov / RETA authorities JSON index."""
    data_path = Path(__file__).resolve().parent.parent / "data" / "official_authorities.json"
    return json.loads(data_path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# 4. Nationwide Crane & Rigging (NCCCO Mobile Crane / Rigger / Signalperson)
# ---------------------------------------------------------------------------

OSHA_1926_1408_TABLE_A: list[tuple[float, float, str]] = [
    (50.0, 10.0, "Up to 50 kV"),
    (200.0, 15.0, "Over 50 kV to 200 kV"),
    (350.0, 20.0, "Over 200 kV to 350 kV"),
    (500.0, 25.0, "Over 350 kV to 500 kV"),
    (750.0, 35.0, "Over 500 kV to 750 kV"),
    (1000.0, 45.0, "Over 750 kV to 1,000 kV"),
]


def nccco_net_load_chart_capacity(
    gross_capacity_lb: float,
    deductions_lb: dict[str, float] | list[float],
    payload_lb: float | None = None,
) -> dict[str, Any]:
    """
    Compute NCCCO Net Capacity = Gross Chart Capacity - Total Deductions
    (main hook block, headache ball, stowed jib, rigging, spreader bar, wire rope).
    """
    if gross_capacity_lb <= 0:
        raise ValueError("gross_capacity_lb must be > 0.")
    if isinstance(deductions_lb, dict):
        items = {k: float(v) for k, v in deductions_lb.items()}
        if any(v < 0 for v in items.values()):
            raise ValueError("Deduction weights cannot be negative.")
        total_deductions = sum(items.values())
    else:
        vals = [float(v) for v in deductions_lb]
        if any(v < 0 for v in vals):
            raise ValueError("Deduction weights cannot be negative.")
        total_deductions = sum(vals)
        items = {f"item_{i+1}": v for i, v in enumerate(vals)}

    net_capacity = gross_capacity_lb - total_deductions
    out: dict[str, Any] = {
        "gross_capacity_lb": _round(gross_capacity_lb, 2),
        "total_deductions_lb": _round(total_deductions, 2),
        "net_capacity_lb": _round(net_capacity, 2),
        "deductions_breakdown": items,
        "code_reference": "NCCCO Mobile Crane Load Chart Deductions (Gross -> Net)",
    }
    if payload_lb is not None:
        if payload_lb < 0:
            raise ValueError("payload_lb cannot be negative.")
        utilization_pct = (payload_lb / net_capacity * 100.0) if net_capacity > 0 else 999.9
        out["payload_lb"] = _round(payload_lb, 2)
        out["remaining_margin_lb"] = _round(net_capacity - payload_lb, 2)
        out["net_utilization_pct"] = _round(utilization_pct, 2)
        out["compliant"] = net_capacity > 0 and payload_lb <= net_capacity
    return out


def rigging_sling_tension_2leg(
    load_lb: float,
    sling_length_ft: float,
    vertical_height_ft: float,
) -> dict[str, Any]:
    """
    Deterministic ASME B30.9 / NCCCO Rigger 2-leg bridle sling tension using exact L/H geometry:
      Tension_per_leg = (Load / 2) * (L / H)
    """
    if load_lb <= 0 or sling_length_ft <= 0 or vertical_height_ft <= 0:
        raise ValueError("load_lb, sling_length_ft, and vertical_height_ft must all be > 0.")
    if vertical_height_ft > sling_length_ft:
        raise ValueError("vertical_height_ft (H) cannot exceed sling_length_ft (L).")
    lh_multiplier = sling_length_ft / vertical_height_ft
    tension_per_leg = (load_lb / 2.0) * lh_multiplier
    angle_deg = math.degrees(math.asin(vertical_height_ft / sling_length_ft))
    hazard = round(angle_deg, 6) < 30.0
    return {
        "load_lb": _round(load_lb, 2),
        "sling_length_ft": _round(sling_length_ft, 3),
        "vertical_height_ft": _round(vertical_height_ft, 3),
        "lh_multiplier": _round(lh_multiplier, 4),
        "horizontal_angle_deg": _round(angle_deg, 2),
        "tension_per_leg_lb": _round(tension_per_leg, 2),
        "below_30_deg_hazard": hazard,
        "code_reference": "ASME B30.9 / NCCCO Rigger Level I & II",
        "advisory": (
            "CRITICAL HAZARD: Horizontal sling angle is below 30 degrees (L/H > 2.0x). Re-rig with longer slings or a spreader bar."
            if hazard
            else f"Sling angle {angle_deg:.1f} deg -> L/H tension multiplier = {lh_multiplier:.3f}x."
        ),
    }


def osha_1926_1408_power_line_clearance(voltage_kv: float | None = None) -> dict[str, Any]:
    """
    Look up OSHA 29 CFR 1926.1408 Table A minimum power-line clearance distance for cranes.
    Pass voltage_kv=None when line voltage is unknown (mandates 20 ft minimum clearance).
    """
    if voltage_kv is None:
        return {
            "voltage_kv": None,
            "voltage_bracket": "Unknown voltage (default rule)",
            "min_clearance_ft": 20.0,
            "code_reference": "OSHA 29 CFR 1926.1408(a)(2) / Table A",
        }
    if voltage_kv < 0:
        raise ValueError("voltage_kv cannot be negative.")
    for max_kv, clearance_ft, label in OSHA_1926_1408_TABLE_A:
        if voltage_kv <= max_kv:
            return {
                "voltage_kv": _round(voltage_kv, 2),
                "voltage_bracket": label,
                "min_clearance_ft": clearance_ft,
                "code_reference": "OSHA 29 CFR 1926.1408 Table A",
            }
    return {
        "voltage_kv": _round(voltage_kv, 2),
        "voltage_bracket": "Over 1,000 kV",
        "min_clearance_ft": None,
        "advisory": "Minimum clearance must be established by the utility owner/operator or a registered professional engineer (PE).",
        "code_reference": "OSHA 29 CFR 1926.1408 Table A",
    }


# ---------------------------------------------------------------------------
# 5. NICET Fire Alarm Systems (NFPA 72 Battery Sizing & 2-Wire NAC Voltage Drop)
# ---------------------------------------------------------------------------

NEC_CH9_TABLE8_COPPER_OHM_PER_KFT: dict[int, float] = {
    18: 7.77,
    16: 4.89,
    14: 3.07,
    12: 1.93,
    10: 1.21,
}
STANDARD_SLA_BATTERY_AH: tuple[int, ...] = (7, 12, 18, 26, 35, 55, 75, 100)


def nfpa72_battery_capacity_ah(
    standby_amps: float,
    alarm_amps: float,
    standby_hours: float = 24.0,
    alarm_minutes: float = 5.0,
    safety_factor: float = 1.20,
) -> dict[str, Any]:
    """
    Compute NFPA 72 secondary power battery capacity:
      Ah = ((I_standby * T_standby_hr) + (I_alarm * (T_alarm_min / 60))) * safety_factor
    """
    if standby_amps < 0 or alarm_amps < 0 or standby_hours <= 0 or alarm_minutes <= 0 or safety_factor < 1.0:
        raise ValueError("Invalid negative current/time or safety_factor < 1.0.")
    standby_ah = standby_amps * standby_hours
    alarm_ah = alarm_amps * (alarm_minutes / 60.0)
    raw_ah = standby_ah + alarm_ah
    required_ah = raw_ah * safety_factor
    next_std = next((s for s in STANDARD_SLA_BATTERY_AH if s >= required_ah), None)
    return {
        "standby_ah": _round(standby_ah, 4),
        "alarm_ah": _round(alarm_ah, 4),
        "raw_ah": _round(raw_ah, 4),
        "safety_factor": _round(safety_factor, 2),
        "required_ah": _round(required_ah, 3),
        "recommended_standard_sla_ah": next_std,
        "code_reference": "NFPA 72 Chapter 10 (Secondary Power Battery Sizing)",
    }


def nfpa72_nac_voltage_drop(
    one_way_ft: float,
    total_amps: float,
    awg: int = 14,
    start_volts: float = 20.4,
    min_device_volts: float = 16.0,
) -> dict[str, Any]:
    """
    Compute 2-wire lump-sum NAC voltage drop using NEC Chapter 9 Table 8 copper resistance:
      V_drop = 2 * (one_way_ft / 1000) * R_ohm_per_kft * total_amps
    Defaults to 20.4V secondary battery regulated start voltage (NICET exam standard).
    """
    if one_way_ft < 0 or total_amps < 0 or start_volts <= 0 or min_device_volts <= 0:
        raise ValueError("Invalid negative distance/current or non-positive voltage.")
    if awg not in NEC_CH9_TABLE8_COPPER_OHM_PER_KFT:
        raise ValueError(f"Unsupported AWG {awg}. Supported: {sorted(NEC_CH9_TABLE8_COPPER_OHM_PER_KFT)}.")
    r_kft = NEC_CH9_TABLE8_COPPER_OHM_PER_KFT[awg]
    v_drop = 2.0 * (one_way_ft / 1000.0) * r_kft * total_amps
    eol_volts = start_volts - v_drop
    max_allowable_drop = start_volts - min_device_volts
    pct_drop = (v_drop / start_volts) * 100.0
    compliant = eol_volts >= min_device_volts
    return {
        "awg": awg,
        "resistance_ohm_per_kft": r_kft,
        "one_way_ft": _round(one_way_ft, 2),
        "total_amps": _round(total_amps, 3),
        "start_volts": _round(start_volts, 2),
        "min_device_volts": _round(min_device_volts, 2),
        "voltage_drop_v": _round(v_drop, 3),
        "end_of_line_volts": _round(eol_volts, 3),
        "max_allowable_drop_v": _round(max_allowable_drop, 3),
        "voltage_drop_pct": _round(pct_drop, 2),
        "compliant": compliant,
        "code_reference": "NFPA 72 / NEC Chapter 9 Table 8 (2-Wire NAC Voltage Drop)",
    }


# ---------------------------------------------------------------------------
# 6. US Stationary Engineer (Factor of Evaporation, Efficiency & TDS Blowdown)
# ---------------------------------------------------------------------------

LATENT_HEAT_212F_BTU_LB: float = 970.3


def boiler_factor_of_evaporation(
    steam_enthalpy_btu_lb: float,
    feedwater_temp_f: float,
    actual_steam_lb_hr: float | None = None,
) -> dict[str, Any]:
    """
    Compute Stationary Engineer Factor of Evaporation (FE):
      FE = (h_steam - (T_fw - 32)) / 970.3
    """
    if steam_enthalpy_btu_lb <= 0 or feedwater_temp_f < 32.0:
        raise ValueError("steam_enthalpy_btu_lb must be > 0 and feedwater_temp_f >= 32 F.")
    h_fw = feedwater_temp_f - 32.0
    if steam_enthalpy_btu_lb <= h_fw:
        raise ValueError("steam_enthalpy_btu_lb must exceed feedwater enthalpy.")
    fe = (steam_enthalpy_btu_lb - h_fw) / LATENT_HEAT_212F_BTU_LB
    out: dict[str, Any] = {
        "steam_enthalpy_btu_lb": _round(steam_enthalpy_btu_lb, 2),
        "feedwater_enthalpy_btu_lb": _round(h_fw, 2),
        "factor_of_evaporation": _round(fe, 4),
        "code_reference": "ASME / NIULPE Stationary Engineer Steam Math (970.3 BTU/lb)",
    }
    if actual_steam_lb_hr is not None:
        if actual_steam_lb_hr < 0:
            raise ValueError("actual_steam_lb_hr cannot be negative.")
        eq_evap = actual_steam_lb_hr * fe
        out["equivalent_evaporation_lb_hr"] = _round(eq_evap, 2)
        out["developed_bhp"] = _round(eq_evap / BHP_STEAM_LB_PER_HR, 2)
    return out


def boiler_thermal_efficiency_pct(
    steam_lb_hr: float,
    steam_enthalpy_btu_lb: float,
    feedwater_temp_f: float,
    fuel_rate: float,
    fuel_hhv_btu: float,
) -> dict[str, Any]:
    """
    Direct-method boiler thermal efficiency:
      Efficiency (%) = [Steam_lb_hr * (h_steam - (T_fw - 32))] / (Fuel_rate * Fuel_HHV) * 100
    """
    if steam_lb_hr <= 0 or fuel_rate <= 0 or fuel_hhv_btu <= 0 or feedwater_temp_f < 32.0:
        raise ValueError("All flow, enthalpy, and HHV inputs must be positive (T_fw >= 32 F).")
    h_fw = feedwater_temp_f - 32.0
    heat_output = steam_lb_hr * (steam_enthalpy_btu_lb - h_fw)
    heat_input = fuel_rate * fuel_hhv_btu
    eff = (heat_output / heat_input) * 100.0
    return {
        "heat_output_btu_hr": _round(heat_output, 2),
        "heat_input_btu_hr": _round(heat_input, 2),
        "thermal_efficiency_pct": _round(eff, 2),
        "code_reference": "ASME PTC 4 / Stationary Engineer Direct Efficiency",
    }


def boiler_tds_blowdown_rate(
    steam_lb_hr: float,
    makeup_tds_ppm: float,
    max_boiler_tds_ppm: float,
) -> dict[str, Any]:
    """
    Compute Stationary Engineer Boiler TDS Cycles of Concentration & Continuous Blowdown:
      C = TDS_boiler / TDS_makeup
      Blowdown_lb_hr = Steam_lb_hr / (C - 1)
    """
    if steam_lb_hr <= 0 or makeup_tds_ppm <= 0 or max_boiler_tds_ppm <= makeup_tds_ppm:
        raise ValueError("Require steam_lb_hr > 0 and max_boiler_tds_ppm > makeup_tds_ppm > 0.")
    cycles = max_boiler_tds_ppm / makeup_tds_ppm
    blowdown_lb_hr = steam_lb_hr / (cycles - 1.0)
    feedwater_lb_hr = steam_lb_hr + blowdown_lb_hr
    blowdown_pct_of_fw = (blowdown_lb_hr / feedwater_lb_hr) * 100.0
    return {
        "cycles_of_concentration": _round(cycles, 2),
        "blowdown_lb_hr": _round(blowdown_lb_hr, 2),
        "required_feedwater_lb_hr": _round(feedwater_lb_hr, 2),
        "blowdown_pct_of_feedwater": _round(blowdown_pct_of_fw, 2),
        "code_reference": "ABMA / ASME Boiler Water Chemistry (S / (C - 1))",
    }


# ---------------------------------------------------------------------------
# 7. NFPA 72 Ch. 17 Detector Spacing & ASME / MA Boiler Safety Limits (v1.3.0)
# ---------------------------------------------------------------------------

# NFPA 72 Table 17.6.3.5.1 heat detector spacing multipliers by ceiling height (ft).
NFPA72_HEAT_CEILING_TABLE: tuple[tuple[int, float], ...] = (
    (10, 1.00),
    (12, 0.91),
    (14, 0.84),
    (16, 0.77),
    (18, 0.71),
    (20, 0.64),
    (22, 0.58),
    (24, 0.52),
    (26, 0.46),
    (28, 0.40),
    (30, 0.34),
)


def nfpa72_detector_spacing(
    room_length_ft: float,
    room_width_ft: float,
    nominal_spacing_ft: float = 30.0,
    ceiling_height_ft: float = 10.0,
    heat_listed_spacing_ft: float = 50.0,
    beam_depth_in: float | None = None,
    beam_spacing_ft: float | None = None,
) -> dict[str, Any]:
    """
    Compute NFPA 72 Chapter 17 spot smoke detector grid spacing, Table 17.6.3.5.1
    heat-detector high-ceiling derating (10–30 ft), and solid-beam pocket rules.
    """
    if room_length_ft <= 0 or room_width_ft <= 0 or nominal_spacing_ft <= 0 or ceiling_height_ft <= 0 or heat_listed_spacing_ft <= 0:
        raise ValueError("Room dimensions, nominal spacing, ceiling height, and listed heat spacing must be > 0.")

    cols = max(1, math.ceil(room_length_ft / nominal_spacing_ft))
    rows = max(1, math.ceil(room_width_ft / nominal_spacing_ft))
    dx = room_length_ft / cols
    dy = room_width_ft / rows
    corner_diag = math.hypot(dx / 2.0, dy / 2.0)

    heat_mult: float | None = None
    if ceiling_height_ft <= 30.0:
        heat_mult = 0.34
        for max_h, mult in NFPA72_HEAT_CEILING_TABLE:
            if ceiling_height_ft <= max_h:
                heat_mult = mult
                break

    beam_ruling: str | None = None
    if beam_depth_in is not None:
        if beam_depth_in < 0:
            raise ValueError("beam_depth_in cannot be negative.")
        depth_pct = ((beam_depth_in / 12.0) / ceiling_height_ft) * 100.0
        if depth_pct <= 10.0:
            beam_ruling = "Smooth ceiling (beam depth <= 10% H): use standard 30-ft nominal smoke spacing"
        elif beam_spacing_ft is not None and beam_spacing_ft < 0.40 * ceiling_height_ft:
            beam_ruling = "Mount smoke detectors on BOTTOM of beams (depth > 10% H and spacing < 0.40 H per NFPA 72 §17.7.3.2.4.2)"
        else:
            beam_ruling = "Mount smoke detectors INSIDE beam pockets / treat as separate bays (depth > 10% H and spacing >= 0.40 H)"

    return {
        "smoke_grid_detectors_required": cols * rows,
        "smoke_grid_layout": f"{cols} x {rows}",
        "actual_spacing_ft": {"length_axis": _round(dx, 1), "width_axis": _round(dy, 1)},
        "max_wall_setback_limit_ft": _round(0.5 * nominal_spacing_ft, 1),
        "max_0_7s_diagonal_limit_ft": _round(0.7 * nominal_spacing_ft, 1),
        "actual_corner_diagonal_ft": _round(corner_diag, 2),
        "dead_air_corner_exclusion_in": 4,
        "heat_table_17_6_3_5_1_multiplier": heat_mult,
        "heat_adjusted_max_spacing_ft": _round(heat_listed_spacing_ft * heat_mult, 1) if heat_mult is not None else None,
        "beam_ceiling_ruling": beam_ruling,
        "code_reference": "NFPA 72 Ch. 17 (Table 17.6.3.5.1 & §17.7.3.2.4.2)",
    }


def asme_boiler_safety_limits(
    mawp_psig: float,
    set_pressure_psig: float | None = None,
) -> dict[str, Any]:
    """
    Compute ASME BPVC Section I / IV & MA M.G.L. c. 146 boiler safety-valve and
    hydrostatic test thresholds from Maximum Allowable Working Pressure (MAWP).
    """
    if mawp_psig <= 0:
        raise ValueError("mawp_psig must be > 0.")
    sp = mawp_psig if set_pressure_psig is None else set_pressure_psig
    if sp <= 0:
        raise ValueError("set_pressure_psig must be > 0.")
    if sp > mawp_psig:
        raise ValueError("Primary safety valve set pressure cannot exceed MAWP (ASME Sec. I PG-67).")

    is_high_pressure_steam = mawp_psig > 15.0
    hydro_test_psig = 1.5 * mawp_psig
    max_accum_psig = 1.06 * mawp_psig
    min_blowdown_psi = max(2.0, 0.02 * sp)
    max_blowdown_psi = max(2.0, 0.04 * sp)
    return {
        "mawp_psig": _round(mawp_psig, 2),
        "set_pressure_psig": _round(sp, 2),
        "steam_classification": "HIGH_PRESSURE (> 15 psig)" if is_high_pressure_steam else "LOW_PRESSURE (<= 15 psig)",
        "hydrostatic_test_psig": _round(hydro_test_psig, 2),
        "max_6pct_accumulation_psig": _round(max_accum_psig, 2),
        "allowed_blowdown_min_psi": _round(min_blowdown_psi, 2),
        "allowed_blowdown_max_psi": _round(max_blowdown_psi, 2),
        "allowed_reseat_min_psig": _round(sp - max_blowdown_psi, 2),
        "allowed_reseat_max_psig": _round(sp - min_blowdown_psi, 2),
        "code_reference": "ASME BPVC Sec. I PG-67/PG-72, Sec. IV & MA M.G.L. c. 146",
    }


def nfpa25_sprinkler_pump_and_s12_fdc(
    baseline_residual_psi: float | None = None,
    current_residual_psi: float | None = None,
    pump_rated_psi: float | None = None,
    pump_churn_psi: float | None = None,
    pump_150_flow_psi: float | None = None,
    fdc_color: str | None = None,
    itm_component: str | None = None,
) -> dict[str, Any]:
    """
    Verify NFPA 25 main drain 10% pressure-drop thresholds, NFPA 20/25 centrifugal
    fire pump churn (<=140%) & 150% flow (>=65%) limits, NYC Local Law 58 FDC cap
    color codes (FDNY S-12), and NFPA 25 ITM intervals (NICET Water-Based ITWBS).
    """
    main_drain: dict[str, Any] | None = None
    if baseline_residual_psi is not None and current_residual_psi is not None and baseline_residual_psi > 0:
        drop_psi = baseline_residual_psi - current_residual_psi
        drop_pct = (drop_psi / baseline_residual_psi) * 100.0
        exceeds = drop_pct > 10.0
        main_drain = {
            "baseline_residual_psi": baseline_residual_psi,
            "current_residual_psi": current_residual_psi,
            "drop_psi": _round(drop_psi, 2),
            "drop_pct": _round(drop_pct, 2),
            "exceeds_10pct_investigation_threshold": exceeds,
            "ruling": (
                "FAIL (>10% drop per NFPA 25 §13.2.5): investigate partially closed valve or water-supply obstruction."
                if exceeds
                else "PASS (<=10% residual pressure drop vs. baseline)."
            ),
        }

    fire_pump: dict[str, Any] | None = None
    if pump_rated_psi is not None and pump_rated_psi > 0:
        max_churn = _round(pump_rated_psi * 1.4, 2)
        min_150 = _round(pump_rated_psi * 0.65, 2)
        fire_pump = {
            "rated_psi": pump_rated_psi,
            "max_allowed_churn_140pct_psi": max_churn,
            "min_allowed_150flow_65pct_psi": min_150,
            "churn_compliant": (pump_churn_psi <= max_churn) if pump_churn_psi is not None else None,
            "flow_150_compliant": (pump_150_flow_psi >= min_150) if pump_150_flow_psi is not None else None,
            "code_reference": "NFPA 20 / NFPA 25 Ch. 8 Centrifugal Fire Pump Performance Curve",
        }

    fdc_map = {
        "green": "NYC Local Law 58 GREEN FDC cap/handle: Automatic Sprinkler System",
        "red": "NYC Local Law 58 RED FDC cap/handle: Standpipe System",
        "yellow": "NYC Local Law 58 YELLOW FDC cap/handle: Combination Standpipe & Sprinkler System",
        "silver": "NYC Local Law 58 SILVER/ALUMINUM FDC cap/handle: Non-Automatic / Dry Sprinkler System",
    }
    fdc_ruling = None
    if fdc_color is not None and str(fdc_color).strip():
        key = str(fdc_color).strip().lower()
        fdc_ruling = fdc_map.get(key, "Unknown color — valid NYC Local Law 58 colors: green, red, yellow, silver")

    itm_map = {
        "control_valves": {"inspect": "Weekly (sealed) / Monthly (locked or electrically supervised)", "test": "Annual full-cycle operate & lubricate", "code": "NFPA 25 Table 13.1.1.2"},
        "waterflow_alarm": {"inspect": "Quarterly (physical damage)", "test": "Quarterly (mechanical/vane) or Semiannual (vane/pressure switch per edition)", "code": "NFPA 25 Table 5.1.1.2"},
        "main_drain": {"inspect": "Verify valve closed & sealed after drain", "test": "Annual (Quarterly if sole supply is via backflow/PRV)", "code": "NFPA 25 §13.2.5"},
        "dry_pipe_trip": {"inspect": "Weekly/Monthly air & priming water", "test": "Annual partial trip; 3-Year full-flow trip (60-sec water delivery limit)", "code": "NFPA 25 §13.4.5.2"},
        "internal_pipe": {"inspect": "5-Year internal obstruction assessment & flushing check", "test": "Full obstruction investigation if tuberculation/MIC found", "code": "NFPA 25 Ch. 14"},
        "gauges": {"inspect": "Weekly (dry/preaction) / Monthly (wet)", "test": "Replace or calibrate every 5 years (+/-3% full scale)", "code": "NFPA 25 §5.3.2"},
        "standpipe_hydro": {"inspect": "Annual hose connections & cabinet check", "test": "5-Year hydrostatic test (200 psi or 50 psi above max) & flow test", "code": "NFPA 25 Ch. 6"},
    }
    if itm_component is not None and str(itm_component).strip():
        itm_result: Any = itm_map.get(str(itm_component).strip().lower())
    else:
        itm_result = itm_map

    return {
        "main_drain_check": main_drain,
        "fire_pump_curve_check": fire_pump,
        "nyc_local_law_58_fdc": fdc_ruling,
        "nfpa25_itm_reference": itm_result,
        "interactive_calculator": "https://safetycodeprep.com/tools/nfpa-25-itm-frequency-fire-pump-calculator/",
        "related_practice_exams": [
            "https://safetycodeprep.com/exams/nicet-water-based/",
            "https://safetycodeprep.com/exams/fdny-s12/",
            "https://safetycodeprep.com/exams/fdny-s13/",
        ],
    }


def us_trade_career_license_finder(
    job_role_or_scenario: str,
    jurisdiction: str | None = None,
) -> dict[str, Any]:
    """
    Map a U.S. blue-collar job role or work scenario to required licensing exams,
    BLS SOC code, official fees, free browser calculators, and direct practice URLs.
    """
    site = "https://safetycodeprep.com"
    query = str(job_role_or_scenario or "").strip().lower()
    jur = str(jurisdiction or "").strip().upper()
    profiles = [
        {
            "job_role": "NYC Building Superintendent / Stationary Building Engineer",
            "bls_soc": "49-9071 / 47-2152",
            "jurisdiction": "NYC",
            "keywords": ["superintendent", "super", "building engineer", "standpipe", "sprinkler", "s-12", "s-13", "s-95", "nyc building", "maintenance manager"],
            "required_credentials": ["FDNY S-12 (Citywide Sprinkler)", "FDNY S-13 (Citywide Standpipe <=300 ft; S-14 >300 ft)", "FDNY S-95 (Fire Alarm Panel Supervision)"],
            "exam_specs": "S-12: 75Q/135m (70%) · S-13: 75Q/135m (70%) · S-95: 35Q/53m (70%) at 9 MetroTech Center",
            "official_fee": "$25 exam / $15 3-yr renewal per COF (paid to NYC FDNY)",
            "practice_urls": [f"{site}/exams/fdny-s12/", f"{site}/exams/fdny-s13/", f"{site}/exams/fdny-s95/"],
            "free_tool_urls": [f"{site}/tools/nfpa-25-itm-frequency-fire-pump-calculator/", f"{site}/tools/fdny-facp-signal-decoder/"],
            "safetycodeprep_pricing": "$29.90 one-time lifetime buyout unlocks all 9 FDNY COF tracks",
        },
        {
            "job_role": "NYC Theater, Nightclub, Concert Venue & Event Safety Personnel",
            "bls_soc": "39-3031 / 33-9032",
            "jurisdiction": "NYC",
            "keywords": ["theater", "theatre", "nightclub", "venue", "concert", "event", "festival", "crowd", "museum", "arena", "stadium", "assembly", "f-03", "f-04", "f03", "f04", "bar", "club"],
            "required_credentials": ["FDNY F-03 (Indoor Place of Assembly >=75 persons, incl. theaters)", "FDNY F-04 (Temporary / Outdoor Place of Assembly >=200 persons, citywide)"],
            "exam_specs": "F-03: 25Q/38m (70%) · F-04: 20Q/30m (70%); passing F-03 lets you add F-04 for +$25 with no retest",
            "official_fee": "$25 exam (+$25 to add F-04 after F-03) / $15 3-yr renewal",
            "practice_urls": [f"{site}/exams/fdny-f03-f04/"],
            "free_tool_urls": [f"{site}/tools/fdny-cof-quick-checker/"],
            "safetycodeprep_pricing": "$29.90 one-time lifetime buyout unlocks all 9 FDNY COF tracks",
        },
        {
            "job_role": "NYC School, Commercial Office, Hospital, Hotel & Factory Drill Conductor",
            "bls_soc": "11-9199 / 29-9011",
            "jurisdiction": "NYC",
            "keywords": ["drill", "school", "office", "hospital", "nursing", "hotel", "factory", "conductor", "coordinator", "f-07", "w-07", "f07", "w07", "emergency drill"],
            "required_credentials": ["FDNY F-07 (premises-related) or W-07 (citywide) Fire & Non-Fire Emergency Drill Conductor (non-FLSD/F-80 buildings)"],
            "exam_specs": "40Q/61m (70%, 28/40); Appendix E Tables 4.1/4.2 provided; NO AIP; NO same-day retake",
            "official_fee": "$25 exam (+2% card fee) / $15 3-yr renewal",
            "practice_urls": [f"{site}/exams/fdny-f07-w07/"],
            "free_tool_urls": [f"{site}/tools/fdny-cof-quick-checker/"],
            "safetycodeprep_pricing": "$29.90 one-time lifetime buyout unlocks all 9 FDNY COF tracks",
        },
        {
            "job_role": "NYC Homeless Shelter Fire Guard",
            "bls_soc": "33-9032",
            "jurisdiction": "NYC",
            "keywords": ["shelter", "homeless", "transitional", "f-02", "f02", "overnight", "e-bike", "lithium"],
            "required_credentials": ["FDNY F-02 Fire Guard for Shelters"],
            "exam_specs": "25Q/38m (70%, 18/25) closed-book CBT at 9 MetroTech Center",
            "official_fee": "$25 exam / $15 3-yr renewal",
            "practice_urls": [f"{site}/exams/fdny-f02/"],
            "free_tool_urls": [f"{site}/tools/fdny-50000-sqft-fire-guard-calculator/", f"{site}/tools/fdny-cof-quick-checker/"],
            "safetycodeprep_pricing": "$29.90 one-time lifetime buyout unlocks all 9 FDNY COF tracks",
        },
        {
            "job_role": "NYC High-Rise Fire & Life Safety Director (FLSD)",
            "bls_soc": "11-9199 / 33-1021",
            "jurisdiction": "NYC",
            "keywords": ["flsd", "high-rise", "high rise", "fire safety director", "life safety director", "eap", "f-89", "t-89", "n-85", "z-89", "tower", "manhattan hotel"],
            "required_credentials": ["FDNY FLSD F-89 / T-89 (31-hr course + N-85 Fire + Z-89 Non-Fire EAP + On-Site Practical)"],
            "exam_specs": "N-85: 120Q/186m (70%) + Z-89: 55Q/83m (70%); online appointment required (no walk-in); 9-9-1 COC window",
            "official_fee": "$25 per CBT + $750 F-89 / $445 T-89 on-site practical + $25 card",
            "practice_urls": [f"{site}/exams/fdny-flsd/"],
            "free_tool_urls": [f"{site}/tools/fdny-facp-signal-decoder/", f"{site}/tools/fdny-cof-quick-checker/"],
            "safetycodeprep_pricing": "$49.00 one-time lifetime buyout (FDNY FLSD track)",
        },
        {
            "job_role": "NYC Welder, Roofer, Plumber & Hot Work Fire Watch",
            "bls_soc": "51-4121 / 47-2181",
            "jurisdiction": "NYC",
            "keywords": ["welder", "welding", "torch", "hot work", "roofer", "roofing", "plumber", "brazing", "solder", "f-60", "g-60", "f60", "g60", "acetylene"],
            "required_credentials": ["FDNY F-60 Fire Guard for Torch Operations", "FDNY G-60 Torch Use of Flammable Gases (for operator)"],
            "exam_specs": "F-60: 25Q/38m (70%) · G-60: 35Q/53m (70%) closed-book CBT at 9 MetroTech Center",
            "official_fee": "$25 exam / $15 3-yr renewal per COF",
            "practice_urls": [f"{site}/exams/fdny-f60-g60/"],
            "free_tool_urls": [f"{site}/tools/fdny-hot-work-clearance-checker/"],
            "safetycodeprep_pricing": "$29.90 one-time lifetime buyout unlocks all 9 FDNY COF tracks",
        },
        {
            "job_role": "NYC Impairment Fire Guard & Building Security Fire Watch",
            "bls_soc": "33-9032",
            "jurisdiction": "NYC",
            "keywords": ["fire guard", "fire watch", "impairment", "f-01", "f01", "concierge", "security", "porter", "lobby", "outage"],
            "required_credentials": ["FDNY F-01 Citywide Fire Guard for Impairment", "FDNY S-95 Supervision of Fire Alarm Systems (if monitoring FACP)"],
            "exam_specs": "F-01: 20Q/30m (70%) · S-95: 35Q/53m (70%)",
            "official_fee": "$25 exam / $15 3-yr renewal per COF",
            "practice_urls": [f"{site}/exams/fdny-f01/", f"{site}/exams/fdny-s95/"],
            "free_tool_urls": [f"{site}/tools/fdny-50000-sqft-fire-guard-calculator/", f"{site}/tools/fdny-facp-signal-decoder/"],
            "safetycodeprep_pricing": "$29.90 one-time lifetime buyout unlocks all 9 FDNY COF tracks",
        },
        {
            "job_role": "Commercial Fire Sprinkler Inspector (NFPA 25 ITM)",
            "bls_soc": "47-2152 / 49-9099",
            "jurisdiction": "US",
            "keywords": ["sprinkler inspector", "water-based", "water based", "nfpa 25", "itwbs", "fire pump", "backflow", "main drain", "nicet water", "itm"],
            "required_credentials": ["NICET Inspection & Testing of Water-Based Systems (ITWBS) Level I & II (excludes NFPA 13 Layout)"],
            "exam_specs": "L1: 115Q/125m · L2: 168Q/185m (500+ scaled score, Pearson VUE open-book)",
            "official_fee": "$235 (L1) / $325 (L2) paid to NICET (eff. Aug 1, 2026)",
            "practice_urls": [f"{site}/exams/nicet-water-based/"],
            "free_tool_urls": [f"{site}/tools/nfpa-25-itm-frequency-fire-pump-calculator/"],
            "safetycodeprep_pricing": "$59.00 one-time lifetime buyout (NICET Fire Protection track)",
        },
        {
            "job_role": "Fire Alarm Systems Technician & Low-Voltage Installer (NFPA 72)",
            "bls_soc": "49-2098",
            "jurisdiction": "US",
            "keywords": ["fire alarm", "alarm technician", "low voltage", "nfpa 72", "nec 760", "nicet fire", "fas", "facp installer", "smoke detector"],
            "required_credentials": ["NICET Fire Alarm Systems (FAS) Level I & II"],
            "exam_specs": "Open-book Pearson VUE CBT (NFPA 72, NEC Art. 760, IBC); battery & NAC voltage drop math",
            "official_fee": "Paid directly to NICET (level-tiered)",
            "practice_urls": [f"{site}/exams/nicet-fire-alarm/"],
            "free_tool_urls": [f"{site}/tools/nicet-nfpa72-battery-voltage-drop-calculator/", f"{site}/tools/nfpa-72-smoke-detector-spacing-calculator/"],
            "safetycodeprep_pricing": "$59.00 one-time lifetime buyout (NICET Fire Protection track)",
        },
        {
            "job_role": "Boiler Operator, Custodian Engineer & Stationary Operating Engineer",
            "bls_soc": "51-8021",
            "jurisdiction": "NJ / MN / MA / US",
            "keywords": ["boiler", "custodian", "black seal", "stationary engineer", "fireman", "niulpe", "steam", "power plant", "nj", "minnesota", "mn", "massachusetts", "ma", "blowdown"],
            "required_credentials": ["NJ Black Seal (Low Pressure)", "MN Special / 2nd Class (2-C)", "MA 2nd Class Fireman (Written + Oral)", "US Stationary Engineer / NIULPE"],
            "exam_specs": "NJ: ~50Q (65%) · MN: 50Q (70%) · MA: 50Q + Oral Board (70%) · Stationary: ASME/TDS/FE math",
            "official_fee": "NJ $200 · MN $50 · MA $100 Form BPV-010 (state agencies)",
            "practice_urls": [f"{site}/exams/nj-black-seal/", f"{site}/exams/stationary-engineer/", f"{site}/exams/ma-fireman-boiler/", f"{site}/exams/mn-boiler-license/"],
            "free_tool_urls": [f"{site}/tools/boiler-efficiency-blowdown-cycles-calculator/", f"{site}/tools/asme-boiler-blowdown-simulator/", f"{site}/tools/ma-2nd-class-fireman-oral-board-drill/"],
            "safetycodeprep_pricing": "$29.90 one-time lifetime buyout (Boiler & Plant Ops track)",
        },
        {
            "job_role": "Mobile Crane Operator (TLL / TSS / LBC)",
            "bls_soc": "53-7021",
            "jurisdiction": "US",
            "keywords": ["crane operator", "mobile crane", "nccco", "cco", "tll", "tss", "lbc", "load chart", "heavy equipment"],
            "required_credentials": ["NCCCO Mobile Crane Operator (Core + TLL / TSS Specialty)"],
            "exam_specs": "Core 90Q + Specialty 26Q load charts (70% pass, closed-book CBT)",
            "official_fee": "Paid directly to NCCCO (exam + practical)",
            "practice_urls": [f"{site}/exams/nccco-mobile-crane/"],
            "free_tool_urls": [f"{site}/tools/crane-load-chart-sling-tension-calculator/"],
            "safetycodeprep_pricing": "$59.00 one-time lifetime buyout (NCCCO Crane & Rigging track)",
        },
        {
            "job_role": "Commercial Crane Rigger & Qualified Signalperson",
            "bls_soc": "49-9096 / 47-2061",
            "jurisdiction": "US",
            "keywords": ["rigger", "rigging", "signalperson", "signalman", "flagman", "spotter", "sling", "hand signal", "steel", "ammonia", "refrigeration", "r-717", "caro", "ciro"],
            "required_credentials": ["NCCCO Rigger Level I / II", "NCCCO Qualified Signalperson", "Archived Specialty: RETA CARO / CIRO (R-717 ammonia)"],
            "exam_specs": "Rigger L1 60Q / L2 50Q · Signalperson 60Q/60m · RETA CARO 110Q / CIRO 135Q",
            "official_fee": "Paid directly to NCCCO or RETA",
            "practice_urls": [f"{site}/exams/nccco-rigger/", f"{site}/exams/nccco-signalperson/", f"{site}/exams/reta-caro/", f"{site}/exams/reta-ciro/"],
            "free_tool_urls": [f"{site}/tools/nccco-crane-hand-signals-quiz/", f"{site}/tools/crane-load-chart-sling-tension-calculator/", f"{site}/tools/ammonia-r717-pt-superheat-calculator/"],
            "safetycodeprep_pricing": "$59.00 NCCCO track · $49.00 archived RETA Ammonia track (one-time lifetime)",
        },
    ]

    stop = {"nyc", "usa", "the", "for", "and", "job", "role", "exam", "license", "test"}
    tokens = [t for t in re.split(r"[^a-z0-9-]+", query) if len(t) >= 2 and t not in stop]
    matched: list[dict[str, Any]] = []
    for p in profiles:
        if jur and jur != "ALL":
            j_match = jur in p["jurisdiction"].upper() or (jur == "US" and "US" in p["jurisdiction"])
            if not j_match and (not query or jur != "US"):
                continue
        if not query:
            matched.append({k: v for k, v in p.items() if k != "keywords"})
            continue
        haystack = f"{p['job_role']} {' '.join(p['required_credentials'])} {' '.join(p['keywords'])}".lower()
        if any(kw in query for kw in p["keywords"]) or any(t in haystack for t in tokens):
            matched.append({k: v for k, v in p.items() if k != "keywords"})

    return {
        "query": job_role_or_scenario,
        "jurisdiction_filter": jur or None,
        "total_matches": len(matched),
        "matched_profiles": matched,
        "fallback_guidance": (
            "No exact role matched. Browse all 20 US trade licensing exams and 16 free calculators at /exams/."
            if not matched
            else None
        ),
        "directory_url": f"{site}/exams/",
        "disclaimer": "Independent publisher reference; verify official employer/AHJ licensing mandates directly with NYC FDNY, NICET, NCCCO, NJ DOL, MN DLI, MA DFS, or RETA.",
    }


def fdny_s13_f03_f07_code_checker(
    building_height_ft: float | None = None,
    pressure_tank_psig: float | None = None,
    gravity_tank_temp_f: float | None = None,
    is_combined_sprinkler_standpipe: bool | None = None,
    is_indoor_assembly: bool | None = None,
    occupant_count: int | None = None,
    includes_theater_stage: bool = False,
    drill_occupancy_type: str | None = None,
    is_citywide_drill_conductor: bool | None = None,
    annual_fep_sessions: int | None = None,
) -> dict[str, Any]:
    """
    Deterministic NYC Fire Code rules checker for FDNY S-13 Standpipe,
    F-03/F-04 Place of Assembly, and F-07/W-07 Emergency Drill Conductor.
    """
    site = "https://safetycodeprep.com"
    s13_standpipe: dict[str, Any] | None = None
    if any(v is not None for v in (building_height_ft, pressure_tank_psig, gravity_tank_temp_f, is_combined_sprinkler_standpipe)):
        req_cof = (
            "S-14 (premises-related multi-zone standpipe >300 ft)"
            if building_height_ft is not None and building_height_ft > 300
            else "S-13 (citywide non-multi-zone standpipe <=300 ft · 75Q/135m/70%)"
        )
        s13_standpipe = {
            "required_standpipe_cof": req_cof,
            "building_height_ft": building_height_ft,
            "pressure_tank_psig": pressure_tank_psig,
            "pressure_tank_compliant": (pressure_tank_psig >= 75) if pressure_tank_psig is not None else None,
            "pressure_tank_rule": "2/3 water / 1/3 air at >=75 psig (restore within <=3 hrs if depleted)",
            "gravity_tank_temp_f": gravity_tank_temp_f,
            "gravity_tank_freeze_violation": (gravity_tank_temp_f < 40) if gravity_tank_temp_f is not None else None,
            "gravity_tank_rule": "Maintain water temperature >=40°F to prevent freezing",
            "roof_manifold_rule": "3-way manifold with three 2-1/2 in. capped valves, 18-60 in. above roof",
            "repair_authority": (
                "Combined sprinkler+standpipe riser: requires BOTH S-12 + S-13 for supervision, and licensed Class A/B MFSPC (NOT Master Plumber) for repairs."
                if is_combined_sprinkler_standpipe is True
                else "Standalone non-combined standpipe: S-13 Master Plumber may repair standalone risers; combined risers require Class A/B MFSPC."
            ),
        }

    f03_f04_assembly: dict[str, Any] | None = None
    if is_indoor_assembly is not None or occupant_count is not None:
        indoor_pa = is_indoor_assembly is True and occupant_count is not None and occupant_count >= 75
        outdoor_tpa = is_indoor_assembly is False and occupant_count is not None and occupant_count >= 200
        if indoor_pa:
            verdict = "F-03 required (Indoor PA >=75 · 25Q/38m/70%, incl. Sec. 2 Theaters; passing F-03 lets you add F-04 for +$25 with no retest)."
        elif outdoor_tpa:
            verdict = (
                "F-04 covers Temporary/Outdoor PA >=200 (20Q/30m/70%, excl. Sec. 2 Theaters); add F-03 if performing arts/theater stage rules apply."
                if includes_theater_stage
                else "F-04 required (Citywide Temporary/Outdoor PA >=200 · 20Q/30m/70%, excl. Sec. 2 Theaters)."
            )
        else:
            verdict = "Below statutory NYC Place of Assembly threshold (indoor >=75 / outdoor >=200); verify C of O."
        f03_f04_assembly = {
            "is_indoor_assembly": is_indoor_assembly,
            "occupant_count": occupant_count,
            "includes_theater_stage": bool(includes_theater_stage),
            "required_assembly_cof": verdict,
            "theater_standing_rules": "3-4 ft barriers separating standing area & max 1 standing row behind balcony seats (Sec. 2).",
        }

    f07_w07_drill: dict[str, Any] | None = None
    occ_key = str(drill_occupancy_type or "").strip().lower()
    if occ_key or is_citywide_drill_conductor is not None or annual_fep_sessions is not None:
        schedule_map = {
            "school": "NYS Education Law §807: 12 drills/yr (8 evacuation [4 via secondary egress] + 4 lockdown; 8 between Sept 1-Dec 31 + 2 summer drills).",
            "hospital_i2": "Group I-2 Hospitals (Table 4.2): 12 monthly drills split Day 3 · Evening 6 · Night 3 (NOT 4/4/4).",
            "office_b": "Non-FSD Group B Offices (Table 4.2): quarterly for first 2 years after C of O, then semi-annually.",
            "factory": "NYS Labor Law §279: applies to factories >2 stories with >25 workers (monthly fire drills).",
            "hotel": "Group R-1 non-FLSD Hotels: follow Table 4.2 occupancy schedule + FEP staff training & 3-yr bound logbook.",
            "mixed": "Mixed occupancy: apply the strictest applicable Table 4.2 drill schedule for each zone.",
        }
        f07_w07_drill = {
            "required_drill_cof": (
                "W-07 (citywide across multiple non-FLSD/F-80 buildings · 40Q/61m/70% · Appendix E provided · No AIP · No same-day retake)"
                if is_citywide_drill_conductor is True
                else "F-07 (premises-related single non-FLSD/F-80 building · 40Q/61m/70% · Appendix E provided · No AIP · No same-day retake)"
            ),
            "occupancy_type": occ_key or None,
            "drill_schedule_rule": schedule_map.get(occ_key, "Valid values: school, hospital_i2, office_b, factory, hotel, mixed") if occ_key else None,
            "annual_fep_sessions": annual_fep_sessions,
            "max_computerized_fep_sessions": math.floor(max(annual_fep_sessions, 0) * 0.5) if annual_fep_sessions is not None else None,
            "computerized_cap_rule": "Computerized FEP training may cover AT MOST 50% of required annual sessions (rounded down on odd counts).",
            "logbook_retention": "3-year consecutively numbered bound logbook from date of last entry (excl. FLSD/F-80 buildings).",
        }

    return {
        "s13_standpipe_check": s13_standpipe,
        "f03_f04_assembly_check": f03_f04_assembly,
        "f07_w07_drill_check": f07_w07_drill,
        "related_practice_exams": [
            f"{site}/exams/fdny-s13/",
            f"{site}/exams/fdny-f07-w07/",
            f"{site}/exams/fdny-f03-f04/",
        ],
        "official_sources": [
            "https://www.nyc.gov/site/fdny/business/all-certifications/cof-s13.page",
            "https://www.nyc.gov/site/fdny/business/all-certifications/cof-f07.page",
            "https://www.nyc.gov/site/fdny/business/all-certifications/cof-w07.page",
            "https://www.nyc.gov/site/fdny/business/all-certifications/cof-f03.page",
        ],
    }
