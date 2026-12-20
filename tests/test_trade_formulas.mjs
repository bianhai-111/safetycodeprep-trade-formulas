import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  bhpFromBtu,
  bhpFromSteam,
  boilerHeadFeet,
  boilerHydrostaticPsi,
  compressionRatio,
  fdnyCheckAcetylenePressure,
  fdnyCheckHotWorkClearance,
  fdnyFireGuardCount,
  fdnyImpairmentTagLookup,
  loadOfficialAuthorities,
  r717LiquidSubcooling,
  r717SatPressure,
  r717SatTemp,
  r717SuctionSuperheat,
  safetyValveBlowdownPct,
  steamAndBtuFromBhp,
  validateAsmeBlowdownSequence,
} from "../js/trade_formulas.mjs";

describe("R-717 Anhydrous Ammonia (RETA CARO / CIRO)", () => {
  it("interpolates ASHRAE R-717 saturation P-T anchors and vacuum points", () => {
    const nbp = r717SatPressure(-28);
    assert.equal(nbp.psia, 14.7);
    assert.equal(nbp.psig, 0);
    assert.equal(nbp.is_vacuum, false);

    const low = r717SatPressure(-40);
    assert.equal(low.psia, 10.41);
    assert.equal(low.is_vacuum, true);
    assert.ok(low.in_hg_vac >= 8.6 && low.in_hg_vac <= 8.8);

    const cond = r717SatPressure(86);
    assert.equal(cond.psia, 169.2);
    assert.equal(cond.psig, 154.5);

    const mid = r717SatPressure(5);
    assert.equal(mid.psia, 34.47);
    assert.equal(mid.psig, 19.77);

    const inv = r717SatTemp(15.72, "psig");
    assert.ok(Math.abs(inv.sat_temp_f - 0.0) < 0.05);

    const vacInv = r717SatTemp(8.73, "in_hg_vac");
    assert.ok(Math.abs(vacInv.sat_temp_f - -40.0) < 0.2);

    assert.throws(() => r717SatPressure(-50), RangeError);
    assert.throws(() => r717SatPressure(125), RangeError);
  });

  it("triggers wet compression alarm below 5 F suction superheat", () => {
    const wet = r717SuctionSuperheat(15.72, 3.5);
    assert.equal(wet.wet_compression_alarm, true);
    assert.equal(wet.status, "WET_COMPRESSION_ALARM");
    assert.ok(Math.abs(wet.superheat_f - 3.5) < 0.05);

    const normal = r717SuctionSuperheat(15.72, 12.0);
    assert.equal(normal.wet_compression_alarm, false);
    assert.equal(normal.status, "NORMAL");
  });

  it("computes liquid subcooling and detects flash-gas risk", () => {
    const sub = r717LiquidSubcooling(154.5, 78.0);
    assert.equal(sub.flash_gas_risk, false);
    assert.equal(sub.status, "SUBCOOLED");
    assert.ok(Math.abs(sub.subcooling_f - 8.0) < 0.05);

    const flash = r717LiquidSubcooling(154.5, 86.5);
    assert.equal(flash.flash_gas_risk, true);
    assert.equal(flash.status, "FLASH_GAS_RISK");
  });

  it("converts PSIG to PSIA for compression ratio and guards the raw-PSIG trap", () => {
    const res = compressionRatio(15.7, 180.0);
    assert.equal(res.suction_psia, 30.4);
    assert.equal(res.discharge_psia, 194.7);
    assert.equal(res.absolute_ratio, 6.4);
    assert.equal(res.naive_psig_ratio, 11.46);
    assert.ok(res.trap_error_pct > 75.0);
    assert.match(res.psig_trap_warning, /Never divide raw PSIG/);

    const zeroSuction = compressionRatio(0, 132.3);
    assert.equal(zeroSuction.absolute_ratio, 10.0);
    assert.equal(zeroSuction.naive_psig_ratio, null);
  });
});

describe("ASME Boiler Engineering (NJ Black Seal / MN / MA)", () => {
  it("computes hydrostatic water column head and BHP conversions accurately", () => {
    assert.equal(boilerHydrostaticPsi(100), 43.3);
    assert.equal(boilerHeadFeet(10), 23.1);
    assert.equal(bhpFromSteam(3450), 100);
    assert.equal(bhpFromBtu(3347500), 100);

    const out = steamAndBtuFromBhp(100);
    assert.equal(out.steam_lb_per_hr, 3450);
    assert.equal(out.btu_per_hr, 3347500);
  });

  it("computes safety valve blowdown percentage", () => {
    const res = safetyValveBlowdownPct(150, 144);
    assert.equal(res.blowdown_psi, 6);
    assert.equal(res.blowdown_pct, 4);
    assert.equal(res.within_asme_sec_i_typical_2_to_4_pct, true);
    assert.throws(() => safetyValveBlowdownPct(150, 160), RangeError);
  });

  it("validates ASME bottom blowdown sequence and flags water hammer on mistakes", () => {
    const ok = validateAsmeBlowdownSequence([
      "open_quick",
      "open_slow",
      "close_slow",
      "close_quick",
    ]);
    assert.equal(ok.valid, true);
    assert.equal(ok.water_hammer_alarm, false);
    assert.equal(ok.severity, "SAFE");

    const badClose = validateAsmeBlowdownSequence([
      "open_quick",
      "open_slow",
      "close_quick",
      "close_slow",
    ]);
    assert.equal(badClose.valid, false);
    assert.equal(badClose.water_hammer_alarm, true);
    assert.equal(badClose.severity, "WATER_HAMMER_HAZARD");
    assert.equal(badClose.failed_step_index, 2);

    const badOpen = validateAsmeBlowdownSequence([
      "open_slow",
      "open_quick",
      "close_slow",
      "close_quick",
    ]);
    assert.equal(badOpen.valid, false);
    assert.equal(badOpen.water_hammer_alarm, true);
    assert.equal(badOpen.failed_step_index, 0);
  });
});

describe("NYC FDNY COF Rules & Official 2026 Authorities Index", () => {
  it("evaluates F-01 staffing, 35-ft hot work, 15 psig acetylene, and FDC discs", () => {
    assert.equal(fdnyFireGuardCount(0).fire_guards_required, 0);
    assert.equal(fdnyFireGuardCount(50000).fire_guards_required, 1);
    assert.equal(fdnyFireGuardCount(50001).fire_guards_required, 2);
    assert.equal(fdnyFireGuardCount(125000).fire_guards_required, 3);

    assert.equal(fdnyCheckHotWorkClearance(35).compliant, true);
    const badHw = fdnyCheckHotWorkClearance(20, false);
    assert.equal(badHw.compliant, false);
    assert.equal(badHw.deficit_ft, 15);
    assert.equal(fdnyCheckHotWorkClearance(20, true).compliant, true);

    assert.equal(fdnyCheckAcetylenePressure(15).compliant, true);
    const badAcet = fdnyCheckAcetylenePressure(15.5);
    assert.equal(badAcet.compliant, false);
    assert.equal(badAcet.explosion_hazard, true);

    assert.equal(fdnyImpairmentTagLookup("complete_outage").color, "White");
    assert.equal(fdnyImpairmentTagLookup("partial_outage").color, "Blue");
    assert.equal(fdnyImpairmentTagLookup("valve_tag").color, "Red");
    assert.equal(fdnyImpairmentTagLookup("white").marker, "White FDC Disc");
    assert.equal(fdnyImpairmentTagLookup("blue").marker, "Blue FDC Disc");
    assert.equal(fdnyImpairmentTagLookup("red").marker, "Red Impairment Tag");
  });

  it("verifies exact 2026 official exam fees and statutory facts in JSON index", () => {
    const { authorities } = loadOfficialAuthorities();
    assert.equal(authorities.fdny_cof.fees_usd.initial_exam, 25);
    assert.equal(authorities.nj_black_seal.fees_usd.initial_application_and_exam, 200);
    assert.equal(authorities.nj_black_seal.passing_score_pct, 65);
    assert.equal(authorities.mn_boiler_special.time_limit_minutes, 150);
    assert.equal(authorities.mn_boiler_special.fees_usd.application_and_exam, 50);
    assert.equal(authorities.mn_boiler_special.fees_usd.license_issuance_2yr, 20);
    assert.equal(authorities.ma_2nd_class_fireman.fees_usd.application_and_exam, 100);
    assert.equal(authorities.ma_2nd_class_fireman.written_time_limit_hours_max, 4);
    assert.equal(authorities.ma_2nd_class_fireman.oral_board_required, true);
    assert.equal(authorities.reta_ammonia.fees_usd.initial_exam_member, 570);
    assert.equal(authorities.reta_ammonia.fees_usd.initial_exam_non_member, 865);
    assert.equal(authorities.reta_ammonia.fees_usd.retest_1yr_member, 380);
    assert.equal(authorities.reta_ammonia.fees_usd.retest_1yr_non_member, 580);
  });
});


describe("v1.2.0 NCCCO, NICET & Stationary Engineer formulas", () => {
  it("matches Python parity for NCCCO load charts, slings, NFPA 72 & boiler TDS", async () => {
  const m = await import("../js/trade_formulas.mjs");
  const cap = m.ncccoNetLoadChartCapacity(24000, { main_block: 850, stowed_jib: 1400, rigging: 350 }, 20000);
  assert.equal(cap.net_capacity_lb, 21400);
  assert.equal(cap.compliant, true);

  const sling = m.riggingSlingTension2Leg(10000, 10, 5);
  assert.equal(sling.lh_multiplier, 2);
  assert.equal(sling.tension_per_leg_lb, 10000);
  assert.equal(sling.below_30_deg_hazard, false);

  assert.equal(m.osha19261408PowerLineClearance(null).min_clearance_ft, 20);
  assert.equal(m.osha19261408PowerLineClearance(138).min_clearance_ft, 15);

  const batt = m.nfpa72BatteryCapacityAh(0.25, 1.5, 24, 15, 1.2);
  assert.equal(batt.required_ah, 7.65);
  assert.equal(batt.recommended_standard_sla_ah, 12);

  const vd = m.nfpa72NacVoltageDrop(400, 1.5, 14, 20.4, 16.0);
  assert.equal(vd.voltage_drop_v, 3.684);
  assert.equal(vd.end_of_line_volts, 16.716);
  assert.equal(vd.compliant, true);

  const eff = m.boilerThermalEfficiencyPct(10000, 1190, 200, 12500, 1000);
  assert.equal(eff.thermal_efficiency_pct, 81.76);

  const tds = m.boilerTdsBlowdownRate(20000, 250, 2500);
  assert.equal(tds.cycles_of_concentration, 10);
  assert.ok(Math.abs(tds.blowdown_lb_hr - 2222.22) < 0.05);
});
});


describe("v1.3.0 NFPA 72 Ch. 17 detector spacing & ASME/MA boiler safety limits", () => {
  it("matches Python parity for NFPA 72 Table 17.6.3.5.1, beam rules & ASME limits", async () => {
    const m = await import("../js/trade_formulas.mjs");
    const sp = m.nfpa72DetectorSpacing(60, 40, 30, 20, 50, 30, 6);
    assert.equal(sp.smoke_grid_detectors_required, 4);
    assert.equal(sp.smoke_grid_layout, "2 x 2");
    assert.equal(sp.max_wall_setback_limit_ft, 15);
    assert.equal(sp.max_0_7s_diagonal_limit_ft, 21);
    assert.equal(sp.heat_table_17_6_3_5_1_multiplier, 0.64);
    assert.equal(sp.heat_adjusted_max_spacing_ft, 32);
    assert.ok(sp.beam_ceiling_ruling.includes("BOTTOM of beams"));

    const high = m.nfpa72DetectorSpacing(60, 40, 30, 34, 50);
    assert.equal(high.heat_table_17_6_3_5_1_multiplier, null);

    const lim = m.asmeBoilerSafetyLimits(150);
    assert.equal(lim.steam_classification, "HIGH_PRESSURE (> 15 psig)");
    assert.equal(lim.hydrostatic_test_psig, 225);
    assert.equal(lim.max_6pct_accumulation_psig, 159);
    assert.equal(lim.allowed_blowdown_min_psi, 3);
    assert.equal(lim.allowed_blowdown_max_psi, 6);

    const lp = m.asmeBoilerSafetyLimits(15);
    assert.equal(lp.steam_classification, "LOW_PRESSURE (<= 15 psig)");
    assert.equal(lp.allowed_blowdown_min_psi, 2);
    assert.equal(lp.allowed_blowdown_max_psi, 2);
  });
});

describe("v1.4.0 NFPA 25/S-12, US Trade Career License Finder & FDNY S-13/F-03/F-07", () => {
  it("matches Python parity for all 3 new deterministic rule engines", async () => {
    const m = await import("../js/trade_formulas.mjs");
    const n25 = m.nfpa25SprinklerPumpAndS12Fdc({
      baseline_residual_psi: 100,
      current_residual_psi: 88,
      pump_rated_psi: 100,
      pump_churn_psi: 138,
      pump_150_flow_psi: 68,
      fdc_color: "yellow",
      itm_component: "dry_pipe_trip",
    });
    assert.equal(n25.main_drain_check.exceeds_10pct_investigation_threshold, true);
    assert.equal(n25.main_drain_check.drop_pct, 12);
    assert.equal(n25.fire_pump_curve_check.churn_compliant, true);
    assert.equal(n25.fire_pump_curve_check.flow_150_compliant, true);
    assert.ok(n25.nyc_local_law_58_fdc.includes("Combination"));
    assert.ok(n25.nfpa25_itm_reference.test.includes("60-sec"));

    const roles = m.usTradeCareerLicenseFinder("NYC building superintendent", "NYC");
    assert.ok(roles.total_matches >= 1);
    const firstCreds = roles.matched_profiles[0].required_credentials.join(" ");
    assert.ok(firstCreds.includes("FDNY S-12"));
    assert.ok(firstCreds.includes("FDNY S-13"));
    assert.ok(firstCreds.includes("FDNY S-95"));

    const fdny = m.fdnyS13F03F07CodeChecker({
      building_height_ft: 350,
      pressure_tank_psig: 65,
      gravity_tank_temp_f: 38,
      is_combined_sprinkler_standpipe: true,
      is_indoor_assembly: true,
      occupant_count: 120,
      drill_occupancy_type: "hospital_i2",
      annual_fep_sessions: 3,
    });
    assert.ok(fdny.s13_standpipe_check.required_standpipe_cof.includes("S-14"));
    assert.equal(fdny.s13_standpipe_check.pressure_tank_compliant, false);
    assert.equal(fdny.s13_standpipe_check.gravity_tank_freeze_violation, true);
    assert.ok(fdny.s13_standpipe_check.repair_authority.includes("MFSPC"));
    assert.ok(fdny.f03_f04_assembly_check.required_assembly_cof.includes("F-03 required"));
    assert.ok(fdny.f07_w07_drill_check.drill_schedule_rule.includes("Day 3"));
    assert.equal(fdny.f07_w07_drill_check.max_computerized_fep_sessions, 1);
  });
});
