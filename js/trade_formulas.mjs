/**
 * Deterministic Engineering Formulas for U.S. Trade Licensing Exams (Node ESM · Zero Dependencies).
 *
 * 1:1 parity with python/trade_formulas.py covering:
 * 1. R-717 Anhydrous Ammonia (RETA CARO / CIRO): ASHRAE P-T interpolation (-40 F to +120 F),
 *    suction superheat with < 5 F wet compression alarm, liquid subcooling, and PSIG -> PSIA
 *    absolute compression ratio with explicit direct-PSIG exam trap guard.
 * 2. ASME Boiler Engineering (NJ Black Seal / MN / MA): Hydrostatic head (0.433 psi/ft & 2.31 ft/psi),
 *    BHP (34.5 lb/hr & 33,475 BTU/hr), safety valve blowdown %, and ASME bottom blowdown valve
 *    sequence validator ("Quick-Open First, Slow-Close First") with water hammer alarm.
 * 3. NYC FDNY COF Rules (F-01 / S-95 / F-60 / G-60): 50,000 sq ft ceiling fire guard staffing,
 *    35-ft hot work clearance, 15 psig acetylene limit, White/Blue FDC disc & Red valve tag lookup.
 *
 * Disclaimer: Independent educational reference by SafetyCodePrep (https://safetycodeprep.com).
 * Not affiliated with NYC FDNY, NJ DOL, MN DLI, MA DFS, ASME, or RETA.
 * License: MIT (Copyright 2026 bianhai-111 / SafetyCodePrep)
 */

import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

export const STANDARD_ATM_PSI = 14.7;
export const IN_HG_PER_PSI = 2.036;
export const WET_COMPRESSION_MIN_SUPERHEAT_F = 5.0;

export const WATER_PSI_PER_FOOT = 0.433;
export const WATER_FEET_PER_PSI = 2.31;
export const BHP_STEAM_LB_PER_HR = 34.5;
export const BHP_BTU_PER_HR = 33475.0;

export const FDNY_FIRE_GUARD_AREA_SQ_FT = 50000.0;
export const FDNY_HOT_WORK_CLEARANCE_FT = 35.0;
export const FDNY_ACETYLENE_MAX_PSIG = 15.0;

/** @type {ReadonlyArray<readonly [number, number]>} */
export const R717_SATURATION_TABLE = Object.freeze([
  [-40.0, 10.41],
  [-35.0, 12.05],
  [-30.0, 13.90],
  [-28.0, 14.70], // Normal Boiling Point at 0.0 psig (14.7 psia)
  [-20.0, 18.30],
  [-10.0, 23.74],
  [0.0, 30.42],
  [10.0, 38.51],
  [20.0, 48.21],
  [30.0, 59.74],
  [32.0, 62.29],
  [40.0, 73.32],
  [50.0, 89.19],
  [60.0, 107.60],
  [70.0, 128.80],
  [80.0, 153.00],
  [86.0, 169.20], // Standard ASHRAE condensing rating temperature
  [90.0, 180.60],
  [100.0, 211.90],
  [110.0, 247.00],
  [120.0, 286.40],
]);

export const ASME_CORRECT_BLOWDOWN_SEQUENCE = Object.freeze([
  "open_quick",
  "open_slow",
  "close_slow",
  "close_quick",
]);

const FDNY_IMPAIRMENT_TAGS = Object.freeze({
  complete_outage: Object.freeze({
    marker: "White FDC Disc",
    color: "White",
    location: "Fire Department Connection (FDC) on building exterior",
    meaning: "ENTIRE sprinkler or standpipe fire protection system is completely out of service.",
    code_reference: "NYC Fire Code Section 901.7",
  }),
  partial_outage: Object.freeze({
    marker: "Blue FDC Disc",
    color: "Blue",
    location: "Fire Department Connection (FDC) on building exterior",
    meaning: "PARTIAL fire protection system outage (part of the building remains protected).",
    code_reference: "NYC Fire Code Section 901.7",
  }),
  valve_tag: Object.freeze({
    marker: "Red Impairment Tag",
    color: "Red",
    location: "Main control valve and affected sectional/riser control valves",
    meaning: "Identifies closed or out-of-service fire protection control valves during impairment.",
    code_reference: "NYC Fire Code Section 901.7",
  }),
});

function round(value, digits = 2) {
  const factor = 10 ** digits;
  return Math.round((Number(value) + Number.EPSILON) * factor) / factor;
}

// ==============================================================================
// 1. R-717 ANHYDROUS AMMONIA (RETA CARO / CIRO)
// ==============================================================================

export function r717SatPressure(tempF, atmPsi = STANDARD_ATM_PSI) {
  const minT = R717_SATURATION_TABLE[0][0];
  const maxT = R717_SATURATION_TABLE[R717_SATURATION_TABLE.length - 1][0];
  if (tempF < minT || tempF > maxT) {
    throw new RangeError(
      `Temperature ${tempF} F is out of supported ASHRAE R-717 range (${minT} F to ${maxT} F).`
    );
  }

  let psia = R717_SATURATION_TABLE[R717_SATURATION_TABLE.length - 1][1];
  for (let i = 0; i < R717_SATURATION_TABLE.length - 1; i += 1) {
    const [t0, p0] = R717_SATURATION_TABLE[i];
    const [t1, p1] = R717_SATURATION_TABLE[i + 1];
    if (tempF >= t0 && tempF <= t1) {
      const fraction = t1 !== t0 ? (tempF - t0) / (t1 - t0) : 0;
      psia = p0 + fraction * (p1 - p0);
      break;
    }
  }

  const psig = psia - atmPsi;
  const isVacuum = psia < atmPsi;
  const inHgVac = isVacuum ? (atmPsi - psia) * IN_HG_PER_PSI : 0.0;

  return {
    temp_f: round(tempF, 2),
    psia: round(psia, 2),
    psig: round(psig, 2),
    in_hg_vac: round(inHgVac, 2),
    is_vacuum: isVacuum,
  };
}

export function r717SatTemp(pressure, unit = "psig", atmPsi = STANDARD_ATM_PSI) {
  const normalizedUnit = String(unit).trim().toLowerCase();
  let psia;
  if (normalizedUnit === "psig") {
    psia = pressure + atmPsi;
  } else if (normalizedUnit === "psia") {
    psia = pressure;
  } else if (normalizedUnit === "in_hg_vac") {
    if (pressure < 0) {
      throw new RangeError("Vacuum in inches of mercury (in_hg_vac) must be >= 0.");
    }
    psia = atmPsi - pressure / IN_HG_PER_PSI;
  } else {
    throw new Error("unit must be one of: 'psig', 'psia', 'in_hg_vac'.");
  }

  const minP = R717_SATURATION_TABLE[0][1];
  const maxP = R717_SATURATION_TABLE[R717_SATURATION_TABLE.length - 1][1];
  if (psia < minP || psia > maxP) {
    throw new RangeError(
      `Pressure ${psia.toFixed(2)} psia is out of supported ASHRAE R-717 range (${minP} to ${maxP} psia).`
    );
  }

  let satTempF = R717_SATURATION_TABLE[R717_SATURATION_TABLE.length - 1][0];
  for (let i = 0; i < R717_SATURATION_TABLE.length - 1; i += 1) {
    const [t0, p0] = R717_SATURATION_TABLE[i];
    const [t1, p1] = R717_SATURATION_TABLE[i + 1];
    if (psia >= p0 && psia <= p1) {
      const fraction = p1 !== p0 ? (psia - p0) / (p1 - p0) : 0;
      satTempF = t0 + fraction * (t1 - t0);
      break;
    }
  }

  const psig = psia - atmPsi;
  const isVacuum = psia < atmPsi;
  const inHgVac = isVacuum ? (atmPsi - psia) * IN_HG_PER_PSI : 0.0;

  return {
    sat_temp_f: round(satTempF, 2),
    psia: round(psia, 2),
    psig: round(psig, 2),
    in_hg_vac: round(inHgVac, 2),
    is_vacuum: isVacuum,
  };
}

export function r717SuctionSuperheat(
  suctionPressurePsig,
  actualSuctionTempF,
  atmPsi = STANDARD_ATM_PSI
) {
  const sat = r717SatTemp(suctionPressurePsig, "psig", atmPsi);
  const satTempF = sat.sat_temp_f;
  const superheatF = actualSuctionTempF - satTempF;
  const wetAlarm = superheatF < WET_COMPRESSION_MIN_SUPERHEAT_F;

  let status;
  let advisory;
  if (wetAlarm) {
    status = "WET_COMPRESSION_ALARM";
    advisory =
      `CRITICAL: Suction superheat is ${superheatF.toFixed(2)} F (< 5.0 F threshold). ` +
      "High risk of wet compression / liquid slugging damaging compressor valves, pistons, or rotors.";
  } else if (superheatF > 25.0) {
    status = "HIGH_SUPERHEAT_WARNING";
    advisory =
      `Superheat is ${superheatF.toFixed(2)} F (> 25.0 F). Safe from liquid slugging, ` +
      "but elevated discharge temperatures and reduced compressor capacity may occur.";
  } else {
    status = "NORMAL";
    advisory = `Safe operating suction superheat (${superheatF.toFixed(2)} F) with adequate vapor margin above saturation.`;
  }

  return {
    suction_pressure_psig: round(suctionPressurePsig, 2),
    sat_temp_f: satTempF,
    actual_suction_temp_f: round(actualSuctionTempF, 2),
    superheat_f: round(superheatF, 2),
    wet_compression_alarm: wetAlarm,
    status,
    advisory,
  };
}

export function r717LiquidSubcooling(
  condensingPressurePsig,
  actualLiquidTempF,
  atmPsi = STANDARD_ATM_PSI
) {
  const sat = r717SatTemp(condensingPressurePsig, "psig", atmPsi);
  const satTempF = sat.sat_temp_f;
  const subcoolingF = satTempF - actualLiquidTempF;
  const flashGasRisk = subcoolingF <= 0.0;

  return {
    condensing_pressure_psig: round(condensingPressurePsig, 2),
    sat_temp_f: satTempF,
    actual_liquid_temp_f: round(actualLiquidTempF, 2),
    subcooling_f: round(subcoolingF, 2),
    flash_gas_risk: flashGasRisk,
    status: flashGasRisk ? "FLASH_GAS_RISK" : "SUBCOOLED",
    advisory: flashGasRisk
      ? `WARNING: Subcooling is ${subcoolingF.toFixed(2)} F (<= 0 F). Liquid ammonia is at or above saturation temperature — flash gas may starve expansion devices.`
      : `Liquid is subcooled by ${subcoolingF.toFixed(2)} F below condensing saturation temperature.`,
  };
}

export function compressionRatio(suctionPsig, dischargePsig, atmPsi = STANDARD_ATM_PSI) {
  const suctionPsia = suctionPsig + atmPsi;
  const dischargePsia = dischargePsig + atmPsi;

  if (suctionPsia <= 0) {
    throw new RangeError(`Absolute suction pressure must be > 0 psia (got ${suctionPsia.toFixed(2)} psia).`);
  }
  if (dischargePsia <= 0) {
    throw new RangeError(`Absolute discharge pressure must be > 0 psia (got ${dischargePsia.toFixed(2)} psia).`);
  }
  if (dischargePsia < suctionPsia) {
    throw new RangeError("Discharge pressure cannot be lower than suction pressure.");
  }

  const absRatio = dischargePsia / suctionPsia;
  const naivePsigRatio = suctionPsig > 0 ? dischargePsig / suctionPsig : null;
  const trapErrorPct =
    naivePsigRatio !== null ? (Math.abs(naivePsigRatio - absRatio) / absRatio) * 100.0 : null;

  const psigTrapWarning =
    naivePsigRatio !== null
      ? `EXAM TRAP GUARD: Never divide raw PSIG (${dischargePsig}/${suctionPsig} = ${naivePsigRatio.toFixed(2)}:1). Convert both pressures to PSIA (+${atmPsi}) first -> true ratio is ${absRatio.toFixed(2)}:1 (raw PSIG division is off by ${trapErrorPct.toFixed(1)}%).`
      : `EXAM TRAP GUARD: Suction is at/below 0 psig (${suctionPsig} psig). Raw PSIG division fails or turns negative; PSIA conversion (+${atmPsi}) yields ${absRatio.toFixed(2)}:1.`;

  return {
    suction_psig: round(suctionPsig, 2),
    discharge_psig: round(dischargePsig, 2),
    suction_psia: round(suctionPsia, 2),
    discharge_psia: round(dischargePsia, 2),
    absolute_ratio: round(absRatio, 2),
    naive_psig_ratio: naivePsigRatio !== null ? round(naivePsigRatio, 2) : null,
    trap_error_pct: trapErrorPct !== null ? round(trapErrorPct, 1) : null,
    psig_trap_warning: psigTrapWarning,
  };
}

// ==============================================================================
// 2. ASME BOILER ENGINEERING (NJ BLACK SEAL / MN / MA)
// ==============================================================================

export function boilerHydrostaticPsi(heightFt) {
  if (heightFt < 0) {
    throw new RangeError("Water column height cannot be negative.");
  }
  return round(heightFt * WATER_PSI_PER_FOOT, 3);
}

export function boilerHeadFeet(pressurePsi) {
  if (pressurePsi < 0) {
    throw new RangeError("Pressure cannot be negative.");
  }
  return round(pressurePsi * WATER_FEET_PER_PSI, 3);
}

export function bhpFromSteam(steamLbPerHr) {
  if (steamLbPerHr < 0) {
    throw new RangeError("Steam evaporation rate cannot be negative.");
  }
  return round(steamLbPerHr / BHP_STEAM_LB_PER_HR, 2);
}

export function bhpFromBtu(btuPerHr) {
  if (btuPerHr < 0) {
    throw new RangeError("BTU/hr output cannot be negative.");
  }
  return round(btuPerHr / BHP_BTU_PER_HR, 2);
}

export function steamAndBtuFromBhp(bhp) {
  if (bhp < 0) {
    throw new RangeError("BHP cannot be negative.");
  }
  return {
    bhp: round(bhp, 2),
    steam_lb_per_hr: round(bhp * BHP_STEAM_LB_PER_HR, 2),
    btu_per_hr: round(bhp * BHP_BTU_PER_HR, 2),
  };
}

export function safetyValveBlowdownPct(setPressurePsi, reseatPressurePsi) {
  if (setPressurePsi <= 0) {
    throw new RangeError("Safety valve set pressure must be > 0 psi.");
  }
  if (reseatPressurePsi < 0 || reseatPressurePsi > setPressurePsi) {
    throw new RangeError("Reseat pressure must be between 0 and setPressurePsi.");
  }

  const blowdownPsi = setPressurePsi - reseatPressurePsi;
  const blowdownPct = (blowdownPsi / setPressurePsi) * 100.0;
  return {
    set_pressure_psi: round(setPressurePsi, 2),
    reseat_pressure_psi: round(reseatPressurePsi, 2),
    blowdown_psi: round(blowdownPsi, 2),
    blowdown_pct: round(blowdownPct, 2),
    within_asme_sec_i_typical_2_to_4_pct: blowdownPct >= 2.0 && blowdownPct <= 4.0,
  };
}

export function validateAsmeBlowdownSequence(steps) {
  const normalized = steps.map((s) => String(s).trim().toLowerCase());
  const expected = [...ASME_CORRECT_BLOWDOWN_SEQUENCE];

  const exactMatch =
    normalized.length === expected.length &&
    normalized.every((step, idx) => step === expected[idx]);

  if (exactMatch) {
    return {
      valid: true,
      water_hammer_alarm: false,
      severity: "SAFE",
      failed_step_index: null,
      message:
        "SAFE ASME SEQUENCE: Quick-Opening valve opened first, Slow-Opening valve throttled flow and closed first to prevent water hammer, and Quick-Opening valve sealed last.",
      correct_sequence: expected,
    };
  }

  let failedIdx = 0;
  const maxLen = Math.max(normalized.length, expected.length);
  for (let i = 0; i < maxLen; i += 1) {
    if (normalized[i] !== expected[i]) {
      failedIdx = i;
      break;
    }
  }

  let waterHammer = false;
  let message;
  if (normalized[0] === "open_slow") {
    waterHammer = true;
    message =
      "WATER HAMMER ALARM (Step 1): You opened the Slow-Opening valve first. Snapping the Quick-Opening valve open second exposes blowdown piping to sudden full boiler differential pressure, causing violent water hammer and seat wire-drawing.";
  } else if (
    normalized.length >= 3 &&
    normalized[0] === "open_quick" &&
    normalized[1] === "open_slow" &&
    normalized[2] === "close_quick"
  ) {
    waterHammer = true;
    message =
      "CRITICAL WATER HAMMER ALARM (Step 3): Never close the Quick-Opening valve first under full blowdown velocity! Instant flow cutoff creates a destructive hydraulic pressure spike (water hammer) that can rupture piping and damage the sealing valve seat. Always close the Slow-Opening valve first.";
  } else if (
    normalized.includes("close_quick") &&
    normalized.includes("close_slow") &&
    normalized.indexOf("close_quick") < normalized.indexOf("close_slow")
  ) {
    waterHammer = true;
    message =
      "WATER HAMMER ALARM: Quick-Opening valve was closed before Slow-Opening valve. Always follow 'Quick-Open First, Slow-Close First'.";
  } else {
    const actualLabel = normalized[failedIdx] ?? "<missing step>";
    const expectedLabel = expected[failedIdx] ?? "<no extra steps>";
    message = `INVALID SEQUENCE at Step ${failedIdx + 1}: got '${actualLabel}', expected '${expectedLabel}'. Required ASME order: open_quick -> open_slow -> close_slow -> close_quick.`;
  }

  return {
    valid: false,
    water_hammer_alarm: waterHammer,
    severity: waterHammer ? "WATER_HAMMER_HAZARD" : "SEQUENCE_ERROR",
    failed_step_index: failedIdx,
    message,
    correct_sequence: expected,
  };
}

// ==============================================================================
// 3. NYC FDNY CERTIFICATE OF FITNESS (F-01 / S-95 / F-60 / G-60)
// ==============================================================================

export function fdnyFireGuardCount(affectedSqFt) {
  if (affectedSqFt < 0) {
    throw new RangeError("Affected area cannot be negative.");
  }
  const guards = affectedSqFt === 0 ? 0 : Math.ceil(affectedSqFt / FDNY_FIRE_GUARD_AREA_SQ_FT);
  return {
    affected_sq_ft: round(affectedSqFt, 2),
    fire_guards_required: guards,
    rule: "NYC Fire Code Section 901.7: 1 F-01 fire guard per 50,000 sq ft (or fraction thereof).",
  };
}

export function fdnyCheckHotWorkClearance(distanceFt, combustiblesProtected = false) {
  if (distanceFt < 0) {
    throw new RangeError("Distance cannot be negative.");
  }
  const meetsDistance = distanceFt >= FDNY_HOT_WORK_CLEARANCE_FT;
  const compliant = meetsDistance || combustiblesProtected;
  const deficitFt = Math.max(0.0, FDNY_HOT_WORK_CLEARANCE_FT - distanceFt);

  let advisory;
  if (meetsDistance) {
    advisory =
      `COMPLIANT: ${distanceFt.toFixed(1)} ft meets or exceeds the 35-ft NYC Fire Code Ch. 35 clearance. ` +
      "Maintain a 2-A:20-B:C extinguisher within 30 ft and a minimum 30-minute post-work fire watch.";
  } else if (combustiblesProtected) {
    advisory =
      `CONDITIONALLY COMPLIANT: Distance is ${distanceFt.toFixed(1)} ft (< 35 ft), but immovable combustibles ` +
      "are shielded with approved fire-resistant covers/barriers and continuously monitored by an F-60 fire guard.";
  } else {
    advisory =
      `VIOLATION: Combustibles are ${distanceFt.toFixed(1)} ft away (${deficitFt.toFixed(1)} ft short of the 35-ft rule). ` +
      "Relocate combustibles >= 35 ft away or install approved fire-resistant shielding before starting hot work.";
  }

  return {
    distance_ft: round(distanceFt, 2),
    required_min_ft: FDNY_HOT_WORK_CLEARANCE_FT,
    combustibles_protected: combustiblesProtected,
    deficit_ft: round(deficitFt, 2),
    compliant,
    code_reference: "NYC Fire Code Chapter 35 (F-60 / G-60)",
    advisory,
  };
}

export function fdnyCheckAcetylenePressure(pressurePsig) {
  if (pressurePsig < 0) {
    throw new RangeError("Gauge pressure cannot be negative.");
  }
  const compliant = pressurePsig <= FDNY_ACETYLENE_MAX_PSIG;
  return {
    pressure_psig: round(pressurePsig, 2),
    max_allowed_psig: FDNY_ACETYLENE_MAX_PSIG,
    compliant,
    explosion_hazard: !compliant,
    code_reference: "NYC Fire Code Chapter 35 / NFPA 51B (G-60)",
    advisory: compliant
      ? `SAFE: ${pressurePsig.toFixed(1)} psig is within the 15 psig acetylene limit.`
      : `HAZARD VIOLATION: ${pressurePsig.toFixed(1)} psig exceeds the 15 psig limit! Acetylene becomes chemically unstable and can decompose explosively above 15 psig.`,
  };
}

export function fdnyImpairmentTagLookup(query) {
  const key = String(query).trim().toLowerCase().replace(/[-\s]+/g, "_");
  const aliases = {
    complete: "complete_outage",
    complete_outage: "complete_outage",
    full: "complete_outage",
    full_outage: "complete_outage",
    white: "complete_outage",
    white_disc: "complete_outage",
    partial: "partial_outage",
    partial_outage: "partial_outage",
    blue: "partial_outage",
    blue_disc: "partial_outage",
    valve: "valve_tag",
    valve_tag: "valve_tag",
    red: "valve_tag",
    red_tag: "valve_tag",
  };
  const resolved = aliases[key];
  if (!resolved) {
    throw new Error(
      `Unknown impairment lookup '${query}'. Use 'complete_outage'/'white', 'partial_outage'/'blue', or 'valve_tag'/'red'.`
    );
  }
  return { ...FDNY_IMPAIRMENT_TAGS[resolved] };
}

export function loadOfficialAuthorities() {
  const here = dirname(fileURLToPath(import.meta.url));
  const dataPath = resolve(here, "..", "data", "official_authorities.json");
  return JSON.parse(readFileSync(dataPath, "utf-8"));
}


// ---------------------------------------------------------------------------
// 4. Nationwide Crane & Rigging (NCCCO Mobile Crane / Rigger / Signalperson)
// ---------------------------------------------------------------------------

export const OSHA_1926_1408_TABLE_A = [
  [50, 10, "Up to 50 kV"],
  [200, 15, "Over 50 kV to 200 kV"],
  [350, 20, "Over 200 kV to 350 kV"],
  [500, 25, "Over 350 kV to 500 kV"],
  [750, 35, "Over 500 kV to 750 kV"],
  [1000, 45, "Over 750 kV to 1,000 kV"],
];

export function ncccoNetLoadChartCapacity(grossCapacityLb, deductionsLb, payloadLb = null) {
  if (grossCapacityLb <= 0) {
    throw new RangeError("grossCapacityLb must be > 0.");
  }
  const items = Array.isArray(deductionsLb)
    ? Object.fromEntries(deductionsLb.map((v, i) => [`item_${i + 1}`, Number(v)]))
    : Object.fromEntries(Object.entries(deductionsLb).map(([k, v]) => [k, Number(v)]));
  const vals = Object.values(items);
  if (vals.some((v) => v < 0 || Number.isNaN(v))) {
    throw new RangeError("Deduction weights cannot be negative.");
  }
  const totalDeductions = vals.reduce((a, b) => a + b, 0);
  const netCapacity = grossCapacityLb - totalDeductions;
  const out = {
    gross_capacity_lb: round(grossCapacityLb, 2),
    total_deductions_lb: round(totalDeductions, 2),
    net_capacity_lb: round(netCapacity, 2),
    deductions_breakdown: items,
    code_reference: "NCCCO Mobile Crane Load Chart Deductions (Gross -> Net)",
  };
  if (payloadLb !== null && payloadLb !== undefined) {
    if (payloadLb < 0) throw new RangeError("payloadLb cannot be negative.");
    const util = netCapacity > 0 ? (payloadLb / netCapacity) * 100 : 999.9;
    out.payload_lb = round(payloadLb, 2);
    out.remaining_margin_lb = round(netCapacity - payloadLb, 2);
    out.net_utilization_pct = round(util, 2);
    out.compliant = netCapacity > 0 && payloadLb <= netCapacity;
  }
  return out;
}

export function riggingSlingTension2Leg(loadLb, slingLengthFt, verticalHeightFt) {
  if (loadLb <= 0 || slingLengthFt <= 0 || verticalHeightFt <= 0) {
    throw new RangeError("loadLb, slingLengthFt, and verticalHeightFt must all be > 0.");
  }
  if (verticalHeightFt > slingLengthFt) {
    throw new RangeError("verticalHeightFt (H) cannot exceed slingLengthFt (L).");
  }
  const lh = slingLengthFt / verticalHeightFt;
  const tension = (loadLb / 2) * lh;
  const angleDeg = (Math.asin(verticalHeightFt / slingLengthFt) * 180) / Math.PI;
  const hazard = Number(angleDeg.toFixed(6)) < 30;
  return {
    load_lb: round(loadLb, 2),
    sling_length_ft: round(slingLengthFt, 3),
    vertical_height_ft: round(verticalHeightFt, 3),
    lh_multiplier: round(lh, 4),
    horizontal_angle_deg: round(angleDeg, 2),
    tension_per_leg_lb: round(tension, 2),
    below_30_deg_hazard: hazard,
    code_reference: "ASME B30.9 / NCCCO Rigger Level I & II",
  };
}

export function osha19261408PowerLineClearance(voltageKv = null) {
  if (voltageKv === null || voltageKv === undefined) {
    return {
      voltage_kv: null,
      voltage_bracket: "Unknown voltage (default rule)",
      min_clearance_ft: 20,
      code_reference: "OSHA 29 CFR 1926.1408(a)(2) / Table A",
    };
  }
  if (voltageKv < 0) throw new RangeError("voltageKv cannot be negative.");
  for (const [maxKv, clearanceFt, label] of OSHA_1926_1408_TABLE_A) {
    if (voltageKv <= maxKv) {
      return {
        voltage_kv: round(voltageKv, 2),
        voltage_bracket: label,
        min_clearance_ft: clearanceFt,
        code_reference: "OSHA 29 CFR 1926.1408 Table A",
      };
    }
  }
  return {
    voltage_kv: round(voltageKv, 2),
    voltage_bracket: "Over 1,000 kV",
    min_clearance_ft: null,
    code_reference: "OSHA 29 CFR 1926.1408 Table A",
  };
}

// ---------------------------------------------------------------------------
// 5. NICET Fire Alarm Systems (NFPA 72 Battery Sizing & 2-Wire NAC Voltage Drop)
// ---------------------------------------------------------------------------

export const NEC_CH9_TABLE8_COPPER_OHM_PER_KFT = {
  18: 7.77,
  16: 4.89,
  14: 3.07,
  12: 1.93,
  10: 1.21,
};
const STANDARD_SLA_BATTERY_AH = [7, 12, 18, 26, 35, 55, 75, 100];

export function nfpa72BatteryCapacityAh(
  standbyAmps,
  alarmAmps,
  standbyHours = 24,
  alarmMinutes = 5,
  safetyFactor = 1.2
) {
  if (standbyAmps < 0 || alarmAmps < 0 || standbyHours <= 0 || alarmMinutes <= 0 || safetyFactor < 1) {
    throw new RangeError("Invalid battery sizing parameters.");
  }
  const standbyAh = standbyAmps * standbyHours;
  const alarmAh = alarmAmps * (alarmMinutes / 60);
  const rawAh = standbyAh + alarmAh;
  const requiredAh = rawAh * safetyFactor;
  const recommended = STANDARD_SLA_BATTERY_AH.find((s) => s >= requiredAh) ?? null;
  return {
    standby_ah: round(standbyAh, 4),
    alarm_ah: round(alarmAh, 4),
    raw_ah: round(rawAh, 4),
    safety_factor: round(safetyFactor, 2),
    required_ah: round(requiredAh, 3),
    recommended_standard_sla_ah: recommended,
    code_reference: "NFPA 72 Chapter 10 (Secondary Power Battery Sizing)",
  };
}

export function nfpa72NacVoltageDrop(
  oneWayFt,
  totalAmps,
  awg = 14,
  startVolts = 20.4,
  minDeviceVolts = 16.0
) {
  if (oneWayFt < 0 || totalAmps < 0 || startVolts <= 0 || minDeviceVolts <= 0) {
    throw new RangeError("Invalid voltage drop parameters.");
  }
  const rKft = NEC_CH9_TABLE8_COPPER_OHM_PER_KFT[awg];
  if (rKft === undefined) {
    throw new RangeError(`Unsupported AWG ${awg}.`);
  }
  const vDrop = 2 * (oneWayFt / 1000) * rKft * totalAmps;
  const eolVolts = startVolts - vDrop;
  return {
    awg,
    resistance_ohm_per_kft: rKft,
    one_way_ft: round(oneWayFt, 2),
    total_amps: round(totalAmps, 3),
    start_volts: round(startVolts, 2),
    min_device_volts: round(minDeviceVolts, 2),
    voltage_drop_v: round(vDrop, 3),
    end_of_line_volts: round(eolVolts, 3),
    max_allowable_drop_v: round(startVolts - minDeviceVolts, 3),
    voltage_drop_pct: round((vDrop / startVolts) * 100, 2),
    compliant: eolVolts >= minDeviceVolts,
    code_reference: "NFPA 72 / NEC Chapter 9 Table 8 (2-Wire NAC Voltage Drop)",
  };
}

// ---------------------------------------------------------------------------
// 6. US Stationary Engineer (Factor of Evaporation, Efficiency & TDS Blowdown)
// ---------------------------------------------------------------------------

export const LATENT_HEAT_212F_BTU_LB = 970.3;

export function boilerFactorOfEvaporation(steamEnthalpyBtuLb, feedwaterTempF, actualSteamLbHr = null) {
  if (steamEnthalpyBtuLb <= 0 || feedwaterTempF < 32) {
    throw new RangeError("Invalid steam enthalpy or feedwater temperature.");
  }
  const hFw = feedwaterTempF - 32;
  if (steamEnthalpyBtuLb <= hFw) throw new RangeError("Steam enthalpy must exceed feedwater enthalpy.");
  const fe = (steamEnthalpyBtuLb - hFw) / LATENT_HEAT_212F_BTU_LB;
  const out = {
    steam_enthalpy_btu_lb: round(steamEnthalpyBtuLb, 2),
    feedwater_enthalpy_btu_lb: round(hFw, 2),
    factor_of_evaporation: round(fe, 4),
    code_reference: "ASME / NIULPE Stationary Engineer Steam Math (970.3 BTU/lb)",
  };
  if (actualSteamLbHr !== null && actualSteamLbHr !== undefined) {
    if (actualSteamLbHr < 0) throw new RangeError("actualSteamLbHr cannot be negative.");
    const eqEvap = actualSteamLbHr * fe;
    out.equivalent_evaporation_lb_hr = round(eqEvap, 2);
    out.developed_bhp = round(eqEvap / BHP_STEAM_LB_PER_HR, 2);
  }
  return out;
}

export function boilerThermalEfficiencyPct(steamLbHr, steamEnthalpyBtuLb, feedwaterTempF, fuelRate, fuelHhvBtu) {
  if (steamLbHr <= 0 || fuelRate <= 0 || fuelHhvBtu <= 0 || feedwaterTempF < 32) {
    throw new RangeError("All flow, enthalpy, and HHV inputs must be positive.");
  }
  const hFw = feedwaterTempF - 32;
  const heatOut = steamLbHr * (steamEnthalpyBtuLb - hFw);
  const heatIn = fuelRate * fuelHhvBtu;
  return {
    heat_output_btu_hr: round(heatOut, 2),
    heat_input_btu_hr: round(heatIn, 2),
    thermal_efficiency_pct: round((heatOut / heatIn) * 100, 2),
    code_reference: "ASME PTC 4 / Stationary Engineer Direct Efficiency",
  };
}

export function boilerTdsBlowdownRate(steamLbHr, makeupTdsPpm, maxBoilerTdsPpm) {
  if (steamLbHr <= 0 || makeupTdsPpm <= 0 || maxBoilerTdsPpm <= makeupTdsPpm) {
    throw new RangeError("Require steamLbHr > 0 and maxBoilerTdsPpm > makeupTdsPpm > 0.");
  }
  const cycles = maxBoilerTdsPpm / makeupTdsPpm;
  const blowdown = steamLbHr / (cycles - 1);
  const fw = steamLbHr + blowdown;
  return {
    cycles_of_concentration: round(cycles, 2),
    blowdown_lb_hr: round(blowdown, 2),
    required_feedwater_lb_hr: round(fw, 2),
    blowdown_pct_of_feedwater: round((blowdown / fw) * 100, 2),
    code_reference: "ABMA / ASME Boiler Water Chemistry (S / (C - 1))",
  };
}

// ---------------------------------------------------------------------------
// 7. NFPA 72 Ch. 17 Detector Spacing & ASME / MA Boiler Safety Limits (v1.3.0)
// ---------------------------------------------------------------------------

export const NFPA72_HEAT_CEILING_TABLE = Object.freeze([
  [10, 1.0],
  [12, 0.91],
  [14, 0.84],
  [16, 0.77],
  [18, 0.71],
  [20, 0.64],
  [22, 0.58],
  [24, 0.52],
  [26, 0.46],
  [28, 0.4],
  [30, 0.34],
]);

export function nfpa72DetectorSpacing(
  roomLengthFt,
  roomWidthFt,
  nominalSpacingFt = 30,
  ceilingHeightFt = 10,
  heatListedSpacingFt = 50,
  beamDepthIn = null,
  beamSpacingFt = null
) {
  if (
    roomLengthFt <= 0 ||
    roomWidthFt <= 0 ||
    nominalSpacingFt <= 0 ||
    ceilingHeightFt <= 0 ||
    heatListedSpacingFt <= 0
  ) {
    throw new RangeError("Room dimensions, spacing, ceiling height, and listed heat spacing must be > 0.");
  }

  const cols = Math.max(1, Math.ceil(roomLengthFt / nominalSpacingFt));
  const rows = Math.max(1, Math.ceil(roomWidthFt / nominalSpacingFt));
  const dx = roomLengthFt / cols;
  const dy = roomWidthFt / rows;
  const cornerDiag = Math.hypot(dx / 2, dy / 2);

  let heatMult = null;
  if (ceilingHeightFt <= 30) {
    heatMult = 0.34;
    for (const [maxH, mult] of NFPA72_HEAT_CEILING_TABLE) {
      if (ceilingHeightFt <= maxH) {
        heatMult = mult;
        break;
      }
    }
  }

  let beamRuling = null;
  if (beamDepthIn !== null && beamDepthIn !== undefined) {
    if (beamDepthIn < 0) throw new RangeError("beamDepthIn cannot be negative.");
    const depthPct = ((beamDepthIn / 12) / ceilingHeightFt) * 100;
    if (depthPct <= 10) {
      beamRuling = "Smooth ceiling (beam depth <= 10% H): use standard 30-ft nominal smoke spacing";
    } else if (beamSpacingFt !== null && beamSpacingFt !== undefined && beamSpacingFt < 0.4 * ceilingHeightFt) {
      beamRuling = "Mount smoke detectors on BOTTOM of beams (depth > 10% H and spacing < 0.40 H per NFPA 72 §17.7.3.2.4.2)";
    } else {
      beamRuling = "Mount smoke detectors INSIDE beam pockets / treat as separate bays (depth > 10% H and spacing >= 0.40 H)";
    }
  }

  return {
    smoke_grid_detectors_required: cols * rows,
    smoke_grid_layout: `${cols} x ${rows}`,
    actual_spacing_ft: { length_axis: round(dx, 1), width_axis: round(dy, 1) },
    max_wall_setback_limit_ft: round(0.5 * nominalSpacingFt, 1),
    max_0_7s_diagonal_limit_ft: round(0.7 * nominalSpacingFt, 1),
    actual_corner_diagonal_ft: round(cornerDiag, 2),
    dead_air_corner_exclusion_in: 4,
    heat_table_17_6_3_5_1_multiplier: heatMult,
    heat_adjusted_max_spacing_ft: heatMult !== null ? round(heatListedSpacingFt * heatMult, 1) : null,
    beam_ceiling_ruling: beamRuling,
    code_reference: "NFPA 72 Ch. 17 (Table 17.6.3.5.1 & §17.7.3.2.4.2)",
  };
}

export function asmeBoilerSafetyLimits(mawpPsig, setPressurePsig = null) {
  if (mawpPsig <= 0) throw new RangeError("mawpPsig must be > 0.");
  const sp = setPressurePsig === null || setPressurePsig === undefined ? mawpPsig : setPressurePsig;
  if (sp <= 0) throw new RangeError("setPressurePsig must be > 0.");
  if (sp > mawpPsig) {
    throw new RangeError("Primary safety valve set pressure cannot exceed MAWP (ASME Sec. I PG-67).");
  }

  const isHighPressureSteam = mawpPsig > 15;
  const hydroTestPsig = 1.5 * mawpPsig;
  const maxAccumPsig = 1.06 * mawpPsig;
  const minBlowdownPsi = Math.max(2.0, 0.02 * sp);
  const maxBlowdownPsi = Math.max(2.0, 0.04 * sp);

  return {
    mawp_psig: round(mawpPsig, 2),
    set_pressure_psig: round(sp, 2),
    steam_classification: isHighPressureSteam ? "HIGH_PRESSURE (> 15 psig)" : "LOW_PRESSURE (<= 15 psig)",
    hydrostatic_test_psig: round(hydroTestPsig, 2),
    max_6pct_accumulation_psig: round(maxAccumPsig, 2),
    allowed_blowdown_min_psi: round(minBlowdownPsi, 2),
    allowed_blowdown_max_psi: round(maxBlowdownPsi, 2),
    allowed_reseat_min_psig: round(sp - maxBlowdownPsi, 2),
    allowed_reseat_max_psig: round(sp - minBlowdownPsi, 2),
    code_reference: "ASME BPVC Sec. I PG-67/PG-72, Sec. IV & MA M.G.L. c. 146",
  };
}

export function nfpa25SprinklerPumpAndS12Fdc(opts = {}) {
  const {
    baseline_residual_psi = null,
    current_residual_psi = null,
    pump_rated_psi = null,
    pump_churn_psi = null,
    pump_150_flow_psi = null,
    fdc_color = null,
    itm_component = null,
  } = opts;

  let main_drain_check = null;
  if (baseline_residual_psi !== null && current_residual_psi !== null && baseline_residual_psi > 0) {
    const dropPsi = baseline_residual_psi - current_residual_psi;
    const dropPct = (dropPsi / baseline_residual_psi) * 100;
    const exceeds = dropPct > 10;
    main_drain_check = {
      baseline_residual_psi,
      current_residual_psi,
      drop_psi: round(dropPsi, 2),
      drop_pct: round(dropPct, 2),
      exceeds_10pct_investigation_threshold: exceeds,
      ruling: exceeds
        ? "FAIL (>10% drop per NFPA 25 §13.2.5): investigate partially closed valve or water-supply obstruction."
        : "PASS (<=10% residual pressure drop vs. baseline).",
    };
  }

  let fire_pump_curve_check = null;
  if (pump_rated_psi !== null && pump_rated_psi > 0) {
    const maxChurn = round(pump_rated_psi * 1.4, 2);
    const min150 = round(pump_rated_psi * 0.65, 2);
    fire_pump_curve_check = {
      rated_psi: pump_rated_psi,
      max_allowed_churn_140pct_psi: maxChurn,
      min_allowed_150flow_65pct_psi: min150,
      churn_compliant: pump_churn_psi !== null ? pump_churn_psi <= maxChurn : null,
      flow_150_compliant: pump_150_flow_psi !== null ? pump_150_flow_psi >= min150 : null,
      code_reference: "NFPA 20 / NFPA 25 Ch. 8 Centrifugal Fire Pump Performance Curve",
    };
  }

  const fdcMap = {
    green: "NYC Local Law 58 GREEN FDC cap/handle: Automatic Sprinkler System",
    red: "NYC Local Law 58 RED FDC cap/handle: Standpipe System",
    yellow: "NYC Local Law 58 YELLOW FDC cap/handle: Combination Standpipe & Sprinkler System",
    silver: "NYC Local Law 58 SILVER/ALUMINUM FDC cap/handle: Non-Automatic / Dry Sprinkler System",
  };
  const fdcKey = fdc_color ? String(fdc_color).trim().toLowerCase() : "";
  const nyc_local_law_58_fdc = fdcKey
    ? (fdcMap[fdcKey] ?? "Unknown color — valid NYC Local Law 58 colors: green, red, yellow, silver")
    : null;

  const itmMap = {
    control_valves: { inspect: "Weekly (sealed) / Monthly (locked or electrically supervised)", test: "Annual full-cycle operate & lubricate", code: "NFPA 25 Table 13.1.1.2" },
    waterflow_alarm: { inspect: "Quarterly (physical damage)", test: "Quarterly (mechanical/vane) or Semiannual (vane/pressure switch per edition)", code: "NFPA 25 Table 5.1.1.2" },
    main_drain: { inspect: "Verify valve closed & sealed after drain", test: "Annual (Quarterly if sole supply is via backflow/PRV)", code: "NFPA 25 §13.2.5" },
    dry_pipe_trip: { inspect: "Weekly/Monthly air & priming water", test: "Annual partial trip; 3-Year full-flow trip (60-sec water delivery limit)", code: "NFPA 25 §13.4.5.2" },
    internal_pipe: { inspect: "5-Year internal obstruction assessment & flushing check", test: "Full obstruction investigation if tuberculation/MIC found", code: "NFPA 25 Ch. 14" },
    gauges: { inspect: "Weekly (dry/preaction) / Monthly (wet)", test: "Replace or calibrate every 5 years (+/-3% full scale)", code: "NFPA 25 §5.3.2" },
    standpipe_hydro: { inspect: "Annual hose connections & cabinet check", test: "5-Year hydrostatic test (200 psi or 50 psi above max) & flow test", code: "NFPA 25 Ch. 6" },
  };
  const itmKey = itm_component ? String(itm_component).trim().toLowerCase() : "";
  const nfpa25_itm_reference = itmKey ? (itmMap[itmKey] ?? null) : itmMap;

  return {
    main_drain_check,
    fire_pump_curve_check,
    nyc_local_law_58_fdc,
    nfpa25_itm_reference,
    interactive_calculator: "https://safetycodeprep.com/tools/nfpa-25-itm-frequency-fire-pump-calculator/",
    related_practice_exams: [
      "https://safetycodeprep.com/exams/nicet-water-based/",
      "https://safetycodeprep.com/exams/fdny-s12/",
      "https://safetycodeprep.com/exams/fdny-s13/",
    ],
  };
}

export function usTradeCareerLicenseFinder(jobRoleOrScenario, jurisdiction = null) {
  const site = "https://safetycodeprep.com";
  const query = String(jobRoleOrScenario ?? "").trim().toLowerCase();
  const jur = String(jurisdiction ?? "").trim().toUpperCase();
  const profiles = [
    {
      job_role: "NYC Building Superintendent / Stationary Building Engineer",
      bls_soc: "49-9071 / 47-2152",
      jurisdiction: "NYC",
      keywords: ["superintendent", "super", "building engineer", "standpipe", "sprinkler", "s-12", "s-13", "s-95", "nyc building", "maintenance manager"],
      required_credentials: ["FDNY S-12 (Citywide Sprinkler)", "FDNY S-13 (Citywide Standpipe <=300 ft; S-14 >300 ft)", "FDNY S-95 (Fire Alarm Panel Supervision)"],
      exam_specs: "S-12: 75Q/135m (70%) · S-13: 75Q/135m (70%) · S-95: 35Q/53m (70%) at 9 MetroTech Center",
      official_fee: "$25 exam / $15 3-yr renewal per COF (paid to NYC FDNY)",
      practice_urls: [`${site}/exams/fdny-s12/`, `${site}/exams/fdny-s13/`, `${site}/exams/fdny-s95/`],
      free_tool_urls: [`${site}/tools/nfpa-25-itm-frequency-fire-pump-calculator/`, `${site}/tools/fdny-facp-signal-decoder/`],
      safetycodeprep_pricing: "$29.90 one-time lifetime buyout unlocks all 9 FDNY COF tracks",
    },
    {
      job_role: "NYC Theater, Nightclub, Concert Venue & Event Safety Personnel",
      bls_soc: "39-3031 / 33-9032",
      jurisdiction: "NYC",
      keywords: ["theater", "theatre", "nightclub", "venue", "concert", "event", "festival", "crowd", "museum", "arena", "stadium", "assembly", "f-03", "f-04", "f03", "f04", "bar", "club"],
      required_credentials: ["FDNY F-03 (Indoor Place of Assembly >=75 persons, incl. theaters)", "FDNY F-04 (Temporary / Outdoor Place of Assembly >=200 persons, citywide)"],
      exam_specs: "F-03: 25Q/38m (70%) · F-04: 20Q/30m (70%); passing F-03 lets you add F-04 for +$25 with no retest",
      official_fee: "$25 exam (+$25 to add F-04 after F-03) / $15 3-yr renewal",
      practice_urls: [`${site}/exams/fdny-f03-f04/`],
      free_tool_urls: [`${site}/tools/fdny-cof-quick-checker/`],
      safetycodeprep_pricing: "$29.90 one-time lifetime buyout unlocks all 9 FDNY COF tracks",
    },
    {
      job_role: "NYC School, Commercial Office, Hospital, Hotel & Factory Drill Conductor",
      bls_soc: "11-9199 / 29-9011",
      jurisdiction: "NYC",
      keywords: ["drill", "school", "office", "hospital", "nursing", "hotel", "factory", "conductor", "coordinator", "f-07", "w-07", "f07", "w07", "emergency drill"],
      required_credentials: ["FDNY F-07 (premises-related) or W-07 (citywide) Fire & Non-Fire Emergency Drill Conductor (non-FLSD/F-80 buildings)"],
      exam_specs: "40Q/61m (70%, 28/40); Appendix E Tables 4.1/4.2 provided; NO AIP; NO same-day retake",
      official_fee: "$25 exam (+2% card fee) / $15 3-yr renewal",
      practice_urls: [`${site}/exams/fdny-f07-w07/`],
      free_tool_urls: [`${site}/tools/fdny-cof-quick-checker/`],
      safetycodeprep_pricing: "$29.90 one-time lifetime buyout unlocks all 9 FDNY COF tracks",
    },
    {
      job_role: "NYC Homeless Shelter Fire Guard",
      bls_soc: "33-9032",
      jurisdiction: "NYC",
      keywords: ["shelter", "homeless", "transitional", "f-02", "f02", "overnight", "e-bike", "lithium"],
      required_credentials: ["FDNY F-02 Fire Guard for Shelters"],
      exam_specs: "25Q/38m (70%, 18/25) closed-book CBT at 9 MetroTech Center",
      official_fee: "$25 exam / $15 3-yr renewal",
      practice_urls: [`${site}/exams/fdny-f02/`],
      free_tool_urls: [`${site}/tools/fdny-50000-sqft-fire-guard-calculator/`, `${site}/tools/fdny-cof-quick-checker/`],
      safetycodeprep_pricing: "$29.90 one-time lifetime buyout unlocks all 9 FDNY COF tracks",
    },
    {
      job_role: "NYC High-Rise Fire & Life Safety Director (FLSD)",
      bls_soc: "11-9199 / 33-1021",
      jurisdiction: "NYC",
      keywords: ["flsd", "high-rise", "high rise", "fire safety director", "life safety director", "eap", "f-89", "t-89", "n-85", "z-89", "tower", "manhattan hotel"],
      required_credentials: ["FDNY FLSD F-89 / T-89 (31-hr course + N-85 Fire + Z-89 Non-Fire EAP + On-Site Practical)"],
      exam_specs: "N-85: 120Q/186m (70%) + Z-89: 55Q/83m (70%); online appointment required (no walk-in); 9-9-1 COC window",
      official_fee: "$25 per CBT + $750 F-89 / $445 T-89 on-site practical + $25 card",
      practice_urls: [`${site}/exams/fdny-flsd/`],
      free_tool_urls: [`${site}/tools/fdny-facp-signal-decoder/`, `${site}/tools/fdny-cof-quick-checker/`],
      safetycodeprep_pricing: "$49.00 one-time lifetime buyout (FDNY FLSD track)",
    },
    {
      job_role: "NYC Welder, Roofer, Plumber & Hot Work Fire Watch",
      bls_soc: "51-4121 / 47-2181",
      jurisdiction: "NYC",
      keywords: ["welder", "welding", "torch", "hot work", "roofer", "roofing", "plumber", "brazing", "solder", "f-60", "g-60", "f60", "g60", "acetylene"],
      required_credentials: ["FDNY F-60 Fire Guard for Torch Operations", "FDNY G-60 Torch Use of Flammable Gases (for operator)"],
      exam_specs: "F-60: 25Q/38m (70%) · G-60: 35Q/53m (70%) closed-book CBT at 9 MetroTech Center",
      official_fee: "$25 exam / $15 3-yr renewal per COF",
      practice_urls: [`${site}/exams/fdny-f60-g60/`],
      free_tool_urls: [`${site}/tools/fdny-hot-work-clearance-checker/`],
      safetycodeprep_pricing: "$29.90 one-time lifetime buyout unlocks all 9 FDNY COF tracks",
    },
    {
      job_role: "NYC Impairment Fire Guard & Building Security Fire Watch",
      bls_soc: "33-9032",
      jurisdiction: "NYC",
      keywords: ["fire guard", "fire watch", "impairment", "f-01", "f01", "concierge", "security", "porter", "lobby", "outage"],
      required_credentials: ["FDNY F-01 Citywide Fire Guard for Impairment", "FDNY S-95 Supervision of Fire Alarm Systems (if monitoring FACP)"],
      exam_specs: "F-01: 20Q/30m (70%) · S-95: 35Q/53m (70%)",
      official_fee: "$25 exam / $15 3-yr renewal per COF",
      practice_urls: [`${site}/exams/fdny-f01/`, `${site}/exams/fdny-s95/`],
      free_tool_urls: [`${site}/tools/fdny-50000-sqft-fire-guard-calculator/`, `${site}/tools/fdny-facp-signal-decoder/`],
      safetycodeprep_pricing: "$29.90 one-time lifetime buyout unlocks all 9 FDNY COF tracks",
    },
    {
      job_role: "Commercial Fire Sprinkler Inspector (NFPA 25 ITM)",
      bls_soc: "47-2152 / 49-9099",
      jurisdiction: "US",
      keywords: ["sprinkler inspector", "water-based", "water based", "nfpa 25", "itwbs", "fire pump", "backflow", "main drain", "nicet water", "itm"],
      required_credentials: ["NICET Inspection & Testing of Water-Based Systems (ITWBS) Level I & II (excludes NFPA 13 Layout)"],
      exam_specs: "L1: 115Q/125m · L2: 168Q/185m (500+ scaled score, Pearson VUE open-book)",
      official_fee: "$235 (L1) / $325 (L2) paid to NICET (eff. Aug 1, 2026)",
      practice_urls: [`${site}/exams/nicet-water-based/`],
      free_tool_urls: [`${site}/tools/nfpa-25-itm-frequency-fire-pump-calculator/`],
      safetycodeprep_pricing: "$59.00 one-time lifetime buyout (NICET Fire Protection track)",
    },
    {
      job_role: "Fire Alarm Systems Technician & Low-Voltage Installer (NFPA 72)",
      bls_soc: "49-2098",
      jurisdiction: "US",
      keywords: ["fire alarm", "alarm technician", "low voltage", "nfpa 72", "nec 760", "nicet fire", "fas", "facp installer", "smoke detector"],
      required_credentials: ["NICET Fire Alarm Systems (FAS) Level I & II"],
      exam_specs: "Open-book Pearson VUE CBT (NFPA 72, NEC Art. 760, IBC); battery & NAC voltage drop math",
      official_fee: "Paid directly to NICET (level-tiered)",
      practice_urls: [`${site}/exams/nicet-fire-alarm/`],
      free_tool_urls: [`${site}/tools/nicet-nfpa72-battery-voltage-drop-calculator/`, `${site}/tools/nfpa-72-smoke-detector-spacing-calculator/`],
      safetycodeprep_pricing: "$59.00 one-time lifetime buyout (NICET Fire Protection track)",
    },
    {
      job_role: "Boiler Operator, Custodian Engineer & Stationary Operating Engineer",
      bls_soc: "51-8021",
      jurisdiction: "NJ / MN / MA / US",
      keywords: ["boiler", "custodian", "black seal", "stationary engineer", "fireman", "niulpe", "steam", "power plant", "nj", "minnesota", "mn", "massachusetts", "ma", "blowdown"],
      required_credentials: ["NJ Black Seal (Low Pressure)", "MN Special / 2nd Class (2-C)", "MA 2nd Class Fireman (Written + Oral)", "US Stationary Engineer / NIULPE"],
      exam_specs: "NJ: ~50Q (65%) · MN: 50Q (70%) · MA: 50Q + Oral Board (70%) · Stationary: ASME/TDS/FE math",
      official_fee: "NJ $200 · MN $50 · MA $100 Form BPV-010 (state agencies)",
      practice_urls: [`${site}/exams/nj-black-seal/`, `${site}/exams/stationary-engineer/`, `${site}/exams/ma-fireman-boiler/`, `${site}/exams/mn-boiler-license/`],
      free_tool_urls: [`${site}/tools/boiler-efficiency-blowdown-cycles-calculator/`, `${site}/tools/asme-boiler-blowdown-simulator/`, `${site}/tools/ma-2nd-class-fireman-oral-board-drill/`],
      safetycodeprep_pricing: "$29.90 one-time lifetime buyout (Boiler & Plant Ops track)",
    },
    {
      job_role: "Mobile Crane Operator (TLL / TSS / LBC)",
      bls_soc: "53-7021",
      jurisdiction: "US",
      keywords: ["crane operator", "mobile crane", "nccco", "cco", "tll", "tss", "lbc", "load chart", "heavy equipment"],
      required_credentials: ["NCCCO Mobile Crane Operator (Core + TLL / TSS Specialty)"],
      exam_specs: "Core 90Q + Specialty 26Q load charts (70% pass, closed-book CBT)",
      official_fee: "Paid directly to NCCCO (exam + practical)",
      practice_urls: [`${site}/exams/nccco-mobile-crane/`],
      free_tool_urls: [`${site}/tools/crane-load-chart-sling-tension-calculator/`],
      safetycodeprep_pricing: "$59.00 one-time lifetime buyout (NCCCO Crane & Rigging track)",
    },
    {
      job_role: "Commercial Crane Rigger & Qualified Signalperson",
      bls_soc: "49-9096 / 47-2061",
      jurisdiction: "US",
      keywords: ["rigger", "rigging", "signalperson", "signalman", "flagman", "spotter", "sling", "hand signal", "steel", "ammonia", "refrigeration", "r-717", "caro", "ciro"],
      required_credentials: ["NCCCO Rigger Level I / II", "NCCCO Qualified Signalperson", "Archived Specialty: RETA CARO / CIRO (R-717 ammonia)"],
      exam_specs: "Rigger L1 60Q / L2 50Q · Signalperson 60Q/60m · RETA CARO 110Q / CIRO 135Q",
      official_fee: "Paid directly to NCCCO or RETA",
      practice_urls: [`${site}/exams/nccco-rigger/`, `${site}/exams/nccco-signalperson/`, `${site}/exams/reta-caro/`, `${site}/exams/reta-ciro/`],
      free_tool_urls: [`${site}/tools/nccco-crane-hand-signals-quiz/`, `${site}/tools/crane-load-chart-sling-tension-calculator/`, `${site}/tools/ammonia-r717-pt-superheat-calculator/`],
      safetycodeprep_pricing: "$59.00 NCCCO track · $49.00 archived RETA Ammonia track (one-time lifetime)",
    },
  ];

  const stop = new Set(["nyc", "usa", "the", "for", "and", "job", "role", "exam", "license", "test"]);
  const tokens = query.split(/[^a-z0-9-]+/).filter((t) => t.length >= 2 && !stop.has(t));
  const matched = profiles
    .filter((p) => {
      if (jur && jur !== "ALL") {
        const jMatch = p.jurisdiction.toUpperCase().includes(jur) || (jur === "US" && p.jurisdiction.includes("US"));
        if (!jMatch && (!query || jur !== "US")) return false;
      }
      if (!query) return true;
      const haystack = `${p.job_role} ${p.required_credentials.join(" ")} ${p.keywords.join(" ")}`.toLowerCase();
      return p.keywords.some((kw) => query.includes(kw)) || tokens.some((t) => haystack.includes(t));
    })
    .map(({ keywords: _kw, ...rest }) => rest);

  return {
    query: jobRoleOrScenario ?? "",
    jurisdiction_filter: jur || null,
    total_matches: matched.length,
    matched_profiles: matched,
    fallback_guidance:
      matched.length === 0
        ? "No exact role matched. Browse all 20 US trade licensing exams and 16 free calculators at /exams/."
        : null,
    directory_url: `${site}/exams/`,
    disclaimer: "Independent publisher reference; verify official employer/AHJ licensing mandates directly with NYC FDNY, NICET, NCCCO, NJ DOL, MN DLI, MA DFS, or RETA.",
  };
}

export function fdnyS13F03F07CodeChecker(opts = {}) {
  const {
    building_height_ft = null,
    pressure_tank_psig = null,
    gravity_tank_temp_f = null,
    is_combined_sprinkler_standpipe = null,
    is_indoor_assembly = null,
    occupant_count = null,
    includes_theater_stage = false,
    drill_occupancy_type = null,
    is_citywide_drill_conductor = null,
    annual_fep_sessions = null,
  } = opts;
  const site = "https://safetycodeprep.com";

  let s13_standpipe_check = null;
  if (
    building_height_ft !== null ||
    pressure_tank_psig !== null ||
    gravity_tank_temp_f !== null ||
    is_combined_sprinkler_standpipe !== null
  ) {
    s13_standpipe_check = {
      required_standpipe_cof:
        building_height_ft !== null && building_height_ft > 300
          ? "S-14 (premises-related multi-zone standpipe >300 ft)"
          : "S-13 (citywide non-multi-zone standpipe <=300 ft · 75Q/135m/70%)",
      building_height_ft,
      pressure_tank_psig,
      pressure_tank_compliant: pressure_tank_psig !== null ? pressure_tank_psig >= 75 : null,
      pressure_tank_rule: "2/3 water / 1/3 air at >=75 psig (restore within <=3 hrs if depleted)",
      gravity_tank_temp_f,
      gravity_tank_freeze_violation: gravity_tank_temp_f !== null ? gravity_tank_temp_f < 40 : null,
      gravity_tank_rule: "Maintain water temperature >=40°F to prevent freezing",
      roof_manifold_rule: "3-way manifold with three 2-1/2 in. capped valves, 18-60 in. above roof",
      repair_authority:
        is_combined_sprinkler_standpipe === true
          ? "Combined sprinkler+standpipe riser: requires BOTH S-12 + S-13 for supervision, and licensed Class A/B MFSPC (NOT Master Plumber) for repairs."
          : "Standalone non-combined standpipe: S-13 Master Plumber may repair standalone risers; combined risers require Class A/B MFSPC.",
    };
  }

  let f03_f04_assembly_check = null;
  if (is_indoor_assembly !== null || occupant_count !== null) {
    const indoorPa = is_indoor_assembly === true && occupant_count !== null && occupant_count >= 75;
    const outdoorTpa = is_indoor_assembly === false && occupant_count !== null && occupant_count >= 200;
    let verdict = "Below statutory NYC Place of Assembly threshold (indoor >=75 / outdoor >=200); verify C of O.";
    if (indoorPa) {
      verdict = "F-03 required (Indoor PA >=75 · 25Q/38m/70%, incl. Sec. 2 Theaters; passing F-03 lets you add F-04 for +$25 with no retest).";
    } else if (outdoorTpa) {
      verdict = includes_theater_stage
        ? "F-04 covers Temporary/Outdoor PA >=200 (20Q/30m/70%, excl. Sec. 2 Theaters); add F-03 if performing arts/theater stage rules apply."
        : "F-04 required (Citywide Temporary/Outdoor PA >=200 · 20Q/30m/70%, excl. Sec. 2 Theaters).";
    }
    f03_f04_assembly_check = {
      is_indoor_assembly,
      occupant_count,
      includes_theater_stage: Boolean(includes_theater_stage),
      required_assembly_cof: verdict,
      theater_standing_rules: "3-4 ft barriers separating standing area & max 1 standing row behind balcony seats (Sec. 2).",
    };
  }

  let f07_w07_drill_check = null;
  const occKey = drill_occupancy_type ? String(drill_occupancy_type).trim().toLowerCase() : "";
  if (occKey || is_citywide_drill_conductor !== null || annual_fep_sessions !== null) {
    const scheduleMap = {
      school: "NYS Education Law §807: 12 drills/yr (8 evacuation [4 via secondary egress] + 4 lockdown; 8 between Sept 1-Dec 31 + 2 summer drills).",
      hospital_i2: "Group I-2 Hospitals (Table 4.2): 12 monthly drills split Day 3 · Evening 6 · Night 3 (NOT 4/4/4).",
      office_b: "Non-FSD Group B Offices (Table 4.2): quarterly for first 2 years after C of O, then semi-annually.",
      factory: "NYS Labor Law §279: applies to factories >2 stories with >25 workers (monthly fire drills).",
      hotel: "Group R-1 non-FLSD Hotels: follow Table 4.2 occupancy schedule + FEP staff training & 3-yr bound logbook.",
      mixed: "Mixed occupancy: apply the strictest applicable Table 4.2 drill schedule for each zone.",
    };
    f07_w07_drill_check = {
      required_drill_cof:
        is_citywide_drill_conductor === true
          ? "W-07 (citywide across multiple non-FLSD/F-80 buildings · 40Q/61m/70% · Appendix E provided · No AIP · No same-day retake)"
          : "F-07 (premises-related single non-FLSD/F-80 building · 40Q/61m/70% · Appendix E provided · No AIP · No same-day retake)",
      occupancy_type: occKey || null,
      drill_schedule_rule: occKey ? (scheduleMap[occKey] ?? "Valid values: school, hospital_i2, office_b, factory, hotel, mixed") : null,
      annual_fep_sessions,
      max_computerized_fep_sessions: annual_fep_sessions !== null ? Math.floor(Math.max(annual_fep_sessions, 0) * 0.5) : null,
      computerized_cap_rule: "Computerized FEP training may cover AT MOST 50% of required annual sessions (rounded down on odd counts).",
      logbook_retention: "3-year consecutively numbered bound logbook from date of last entry (excl. FLSD/F-80 buildings).",
    };
  }

  return {
    s13_standpipe_check,
    f03_f04_assembly_check,
    f07_w07_drill_check,
    related_practice_exams: [
      `${site}/exams/fdny-s13/`,
      `${site}/exams/fdny-f07-w07/`,
      `${site}/exams/fdny-f03-f04/`,
    ],
    official_sources: [
      "https://www.nyc.gov/site/fdny/business/all-certifications/cof-s13.page",
      "https://www.nyc.gov/site/fdny/business/all-certifications/cof-f07.page",
      "https://www.nyc.gov/site/fdny/business/all-certifications/cof-w07.page",
      "https://www.nyc.gov/site/fdny/business/all-certifications/cof-f03.page",
    ],
  };
}
