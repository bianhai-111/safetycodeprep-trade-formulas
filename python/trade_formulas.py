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
