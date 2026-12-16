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
