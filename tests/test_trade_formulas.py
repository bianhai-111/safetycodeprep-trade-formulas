"""Comprehensive pytest suite for SafetyCodePrep trade licensing engineering formulas."""

from __future__ import annotations

from pathlib import Path
import sys

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from python import trade_formulas as tf


class TestR717AmmoniaFormulas:
    def test_r717_anchor_points_and_vacuum_nbp(self) -> None:
        # Normal Boiling Point: -28 F = 14.70 psia = 0.0 psig
        nbp = tf.r717_sat_pressure(-28.0)
        assert nbp["psia"] == 14.7
        assert nbp["psig"] == 0.0
        assert nbp["is_vacuum"] is False

        # -40 F sub-atmospheric vacuum (~8.73 in. Hg vac)
        low = tf.r717_sat_pressure(-40.0)
        assert low["psia"] == 10.41
        assert low["is_vacuum"] is True
        assert 8.6 <= low["in_hg_vac"] <= 8.8

        # Standard ASHRAE condensing point 86 F -> 169.2 psia (154.5 psig)
        cond = tf.r717_sat_pressure(86.0)
        assert cond["psia"] == 169.2
        assert cond["psig"] == 154.5

        # Upper bound +120 F -> 286.4 psia (271.7 psig)
        high = tf.r717_sat_pressure(120.0)
        assert high["psia"] == 286.4
        assert high["psig"] == 271.7

    def test_r717_linear_interpolation_and_inverse_lookup(self) -> None:
        # Midpoint between 0 F (30.42 psia) and 10 F (38.51 psia) -> 34.465 -> 34.47 psia
        mid = tf.r717_sat_pressure(5.0)
        assert mid["psia"] == 34.47
        assert mid["psig"] == 19.77

        # Inverse lookup from psig back to saturation temp
        inv = tf.r717_sat_temp(15.72, unit="psig")
        assert inv["sat_temp_f"] == pytest.approx(0.0, abs=0.05)

        # Inverse lookup from inches of mercury vacuum
        vac_inv = tf.r717_sat_temp(8.73, unit="in_hg_vac")
        assert vac_inv["sat_temp_f"] == pytest.approx(-40.0, abs=0.2)

        with pytest.raises(ValueError):
            tf.r717_sat_pressure(-50.0)
        with pytest.raises(ValueError):
            tf.r717_sat_pressure(130.0)

    def test_r717_suction_superheat_wet_compression_alarm(self) -> None:
        # At 15.72 psig (sat temp = 0 F), actual suction = 3.5 F -> 3.5 F superheat (< 5 F ALARM!)
        wet = tf.r717_suction_superheat(15.72, 3.5)
        assert wet["superheat_f"] == pytest.approx(3.5, abs=0.05)
        assert wet["wet_compression_alarm"] is True
        assert wet["status"] == "WET_COMPRESSION_ALARM"

        # At 15.72 psig (sat temp = 0 F), actual suction = 12.0 F -> safe 12 F superheat
        safe = tf.r717_suction_superheat(15.72, 12.0)
        assert safe["superheat_f"] == pytest.approx(12.0, abs=0.05)
        assert safe["wet_compression_alarm"] is False
        assert safe["status"] == "NORMAL"

    def test_r717_liquid_subcooling_and_flash_gas_warning(self) -> None:
        # At 154.5 psig (sat temp = 86 F), actual liquid = 78 F -> 8 F subcooling
        sub = tf.r717_liquid_subcooling(154.5, 78.0)
        assert sub["subcooling_f"] == pytest.approx(8.0, abs=0.05)
        assert sub["flash_gas_risk"] is False
        assert sub["status"] == "SUBCOOLED"

        # Actual liquid >= sat temp -> flash gas warning
        flash = tf.r717_liquid_subcooling(154.5, 86.5)
        assert flash["flash_gas_risk"] is True
        assert flash["status"] == "FLASH_GAS_RISK"

    def test_compression_ratio_psia_vs_psig_trap_guard(self) -> None:
        # Classic RETA exam question: 15.7 psig suction, 180 psig discharge
        # True PSIA ratio = (180 + 14.7) / (15.7 + 14.7) = 194.7 / 30.4 = 6.40:1
        # Naive PSIG trap = 180 / 15.7 = 11.46:1 (wrong by ~79%)
        res = tf.compression_ratio(15.7, 180.0)
        assert res["suction_psia"] == 30.4
        assert res["discharge_psia"] == 194.7
        assert res["absolute_ratio"] == 6.4
        assert res["naive_psig_ratio"] == 11.46
        assert res["trap_error_pct"] > 75.0
        assert "Never divide raw PSIG" in res["psig_trap_warning"]

        # Vacuum suction (0 psig -> 14.7 psia) still computes cleanly in PSIA
        vac_res = tf.compression_ratio(0.0, 132.3)
        assert vac_res["absolute_ratio"] == 10.0
        assert vac_res["naive_psig_ratio"] is None


class TestAsmeBoilerFormulas:
    def test_hydrostatic_head_and_bhp_conversions(self) -> None:
        assert tf.boiler_hydrostatic_psi(100.0) == 43.3
        assert tf.boiler_head_feet(10.0) == 23.1

        assert tf.bhp_from_steam(3450.0) == 100.0
        assert tf.bhp_from_btu(3347500.0) == 100.0

        out = tf.steam_and_btu_from_bhp(100.0)
        assert out["steam_lb_per_hr"] == 3450.0
        assert out["btu_per_hr"] == 3347500.0

    def test_safety_valve_blowdown_percentage(self) -> None:
        # Set 150 psi, reseat 144 psi -> 6 psi / 150 psi = 4.0%
        res = tf.safety_valve_blowdown_pct(150.0, 144.0)
        assert res["blowdown_psi"] == 6.0
        assert res["blowdown_pct"] == 4.0
        assert res["within_asme_sec_i_typical_2_to_4_pct"] is True

        # Out-of-range reseat > set must raise
        with pytest.raises(ValueError):
            tf.safety_valve_blowdown_pct(150.0, 155.0)

    def test_asme_bottom_blowdown_valve_sequence_validator(self) -> None:
        # Correct sequence: Quick-Open First, Slow-Open Second, Slow-Close First, Quick-Close Last
        ok = tf.validate_asme_blowdown_sequence(
            ["open_quick", "open_slow", "close_slow", "close_quick"]
        )
        assert ok["valid"] is True
        assert ok["water_hammer_alarm"] is False
        assert ok["severity"] == "SAFE"

        # Classic fatal mistake: closing Quick-Opening valve first -> CRITICAL WATER HAMMER ALARM
        bad_close = tf.validate_asme_blowdown_sequence(
            ["open_quick", "open_slow", "close_quick", "close_slow"]
        )
        assert bad_close["valid"] is False
        assert bad_close["water_hammer_alarm"] is True
        assert bad_close["severity"] == "WATER_HAMMER_HAZARD"
        assert bad_close["failed_step_index"] == 2

        # Opening Slow valve first -> WATER HAMMER ALARM
        bad_open = tf.validate_asme_blowdown_sequence(
            ["open_slow", "open_quick", "close_slow", "close_quick"]
        )
        assert bad_open["valid"] is False
        assert bad_open["water_hammer_alarm"] is True
        assert bad_open["failed_step_index"] == 0


class TestFdnyCofRulesAndAuthoritiesData:
    def test_fdny_fire_guard_50k_ceil_rule(self) -> None:
        assert tf.fdny_fire_guard_count(0)["fire_guards_required"] == 0
        assert tf.fdny_fire_guard_count(1)["fire_guards_required"] == 1
        assert tf.fdny_fire_guard_count(50000)["fire_guards_required"] == 1
        assert tf.fdny_fire_guard_count(50001)["fire_guards_required"] == 2
        assert tf.fdny_fire_guard_count(125000)["fire_guards_required"] == 3

    def test_fdny_35ft_hot_work_and_15psig_acetylene_and_discs(self) -> None:
        assert tf.fdny_check_hot_work_clearance(35.0)["compliant"] is True
        bad_hw = tf.fdny_check_hot_work_clearance(20.0, combustibles_protected=False)
        assert bad_hw["compliant"] is False
        assert bad_hw["deficit_ft"] == 15.0
        assert tf.fdny_check_hot_work_clearance(20.0, combustibles_protected=True)["compliant"] is True

        assert tf.fdny_check_acetylene_pressure(15.0)["compliant"] is True
        bad_acet = tf.fdny_check_acetylene_pressure(15.5)
        assert bad_acet["compliant"] is False
        assert bad_acet["explosion_hazard"] is True

        assert tf.fdny_impairment_tag_lookup("complete_outage")["color"] == "White"
        assert tf.fdny_impairment_tag_lookup("partial_outage")["color"] == "Blue"
        assert tf.fdny_impairment_tag_lookup("valve_tag")["color"] == "Red"
        assert tf.fdny_impairment_tag_lookup("white")["marker"] == "White FDC Disc"
        assert tf.fdny_impairment_tag_lookup("blue")["marker"] == "Blue FDC Disc"
        assert tf.fdny_impairment_tag_lookup("red")["marker"] == "Red Impairment Tag"

    def test_official_authorities_2026_fees_and_facts_exact(self) -> None:
        data = tf.load_official_authorities()
        auth = data["authorities"]

        # FDNY $25 initial exam fee
        assert auth["fdny_cof"]["fees_usd"]["initial_exam"] == 25
        assert auth["fdny_cof"]["credentials"]["F-01"]["questions"] == 20
        assert auth["fdny_cof"]["credentials"]["S-95"]["questions"] == 35
        assert auth["fdny_cof"]["credentials"]["F-60"]["questions"] == 25
        assert auth["fdny_cof"]["credentials"]["G-60"]["questions"] == 35

        # NJ Black Seal: >100 HP low-pressure trigger, $200 fee, paper MCQ, 65% pass
        nj = auth["nj_black_seal"]
        assert ">100" in nj["low_pressure_licensing_trigger"]
        assert nj["fees_usd"]["initial_application_and_exam"] == 200
        assert nj["passing_score_pct"] == 65
        assert "paper" in nj["exam_delivery"].lower()

        # MN Special: 150 min, $50 + $20
        mn = auth["mn_boiler_special"]
        assert mn["time_limit_minutes"] == 150
        assert mn["fees_usd"]["application_and_exam"] == 50
        assert mn["fees_usd"]["license_issuance_2yr"] == 20

        # MA 2nd Class Fireman: $100, written up to 4 hrs + Oral Board
        ma = auth["ma_2nd_class_fireman"]
        assert ma["fees_usd"]["application_and_exam"] == 100
        assert ma["written_time_limit_hours_max"] == 4
        assert ma["oral_board_required"] is True

        # RETA CARO & CIRO: $570 member / $865 non-member initial; $380 / $580 retest
        reta = auth["reta_ammonia"]
        assert reta["fees_usd"]["initial_exam_member"] == 570
        assert reta["fees_usd"]["initial_exam_non_member"] == 865
        assert reta["fees_usd"]["retest_1yr_member"] == 380
        assert reta["fees_usd"]["retest_1yr_non_member"] == 580
        assert reta["credentials"]["CARO"]["total_questions"] == 110
        assert reta["credentials"]["CIRO"]["total_questions"] == 135


def test_v120_nccco_nicet_stationary():
    from python.trade_formulas import (
        nccco_net_load_chart_capacity,
        rigging_sling_tension_2leg,
        osha_1926_1408_power_line_clearance,
        nfpa72_battery_capacity_ah,
        nfpa72_nac_voltage_drop,
        boiler_factor_of_evaporation,
        boiler_thermal_efficiency_pct,
        boiler_tds_blowdown_rate,
    )

    # NCCCO Gross -> Net capacity
    cap = nccco_net_load_chart_capacity(
        gross_capacity_lb=24000,
        deductions_lb={"main_block": 850, "stowed_jib": 1400, "rigging": 350},
        payload_lb=20000,
    )
    assert cap["total_deductions_lb"] == 2600.0
    assert cap["net_capacity_lb"] == 21400.0
    assert cap["compliant"] is True

    # 2-Leg Sling Angle L/H at exact 30 degrees (L=10, H=5 -> L/H = 2.0)
    sling = rigging_sling_tension_2leg(load_lb=10000, sling_length_ft=10, vertical_height_ft=5)
    assert sling["lh_multiplier"] == 2.0
    assert sling["tension_per_leg_lb"] == 10000.0
    assert sling["below_30_deg_hazard"] is False

    # Below 30 deg hazard
    sling_bad = rigging_sling_tension_2leg(load_lb=10000, sling_length_ft=10, vertical_height_ft=4)
    assert sling_bad["below_30_deg_hazard"] is True

    # OSHA 1926.1408 Table A
    assert osha_1926_1408_power_line_clearance(None)["min_clearance_ft"] == 20.0
    assert osha_1926_1408_power_line_clearance(13.8)["min_clearance_ft"] == 10.0
    assert osha_1926_1408_power_line_clearance(138.0)["min_clearance_ft"] == 15.0
    assert osha_1926_1408_power_line_clearance(345.0)["min_clearance_ft"] == 20.0

    # NICET NFPA 72 battery sizing: 0.25A*24h + 1.5A*(15/60) = 6.375 * 1.20 = 7.65 Ah -> 12 Ah SLA
    batt = nfpa72_battery_capacity_ah(0.25, 1.5, standby_hours=24, alarm_minutes=15, safety_factor=1.20)
    assert batt["required_ah"] == 7.65
    assert batt["recommended_standard_sla_ah"] == 12

    # NICET 2-wire NAC voltage drop (14 AWG, 350 ft, 1.5 A, 20.4 V start)
    vd = nfpa72_nac_voltage_drop(one_way_ft=400, total_amps=1.5, awg=14, start_volts=20.4, min_device_volts=16.0)
    assert vd["voltage_drop_v"] == 3.684
    assert vd["end_of_line_volts"] == 16.716
    assert vd["compliant"] is True

    # Stationary Engineer FE, Efficiency & TDS Blowdown
    fe = boiler_factor_of_evaporation(steam_enthalpy_btu_lb=1195.0, feedwater_temp_f=212.0, actual_steam_lb_hr=34500)
    assert abs(fe["factor_of_evaporation"] - 1.0461) < 0.001
    eff = boiler_thermal_efficiency_pct(10000, 1190.0, 200.0, 12500.0, 1000.0)
    assert eff["thermal_efficiency_pct"] == 81.76
    tds = boiler_tds_blowdown_rate(steam_lb_hr=20000, makeup_tds_ppm=250, max_boiler_tds_ppm=2500)
    assert tds["cycles_of_concentration"] == 10.0
    assert abs(tds["blowdown_lb_hr"] - 2222.22) < 0.05


def test_v130_nfpa72_detector_spacing_and_asme_limits():
    from python.trade_formulas import (
        asme_boiler_safety_limits,
        nfpa72_detector_spacing,
    )

    # 60x40 smooth ceiling @ 30 ft nominal -> 2x2 = 4 detectors; 20 ft ceiling -> heat mult 0.64 -> 32.0 ft
    sp = nfpa72_detector_spacing(
        room_length_ft=60,
        room_width_ft=40,
        nominal_spacing_ft=30,
        ceiling_height_ft=20,
        heat_listed_spacing_ft=50,
        beam_depth_in=30,
        beam_spacing_ft=6,
    )
    assert sp["smoke_grid_detectors_required"] == 4
    assert sp["smoke_grid_layout"] == "2 x 2"
    assert sp["max_wall_setback_limit_ft"] == 15.0
    assert sp["max_0_7s_diagonal_limit_ft"] == 21.0
    assert sp["heat_table_17_6_3_5_1_multiplier"] == 0.64
    assert sp["heat_adjusted_max_spacing_ft"] == 32.0
    assert "BOTTOM of beams" in sp["beam_ceiling_ruling"]

    # Ceiling > 30 ft -> Table 17.6.3.5.1 returns None
    high_ceil = nfpa72_detector_spacing(60, 40, ceiling_height_ft=34)
    assert high_ceil["heat_table_17_6_3_5_1_multiplier"] is None
    assert high_ceil["heat_adjusted_max_spacing_ft"] is None

    # ASME Section I / MA M.G.L. c. 146 @ 150 psig MAWP
    lim = asme_boiler_safety_limits(150.0)
    assert lim["steam_classification"] == "HIGH_PRESSURE (> 15 psig)"
    assert lim["hydrostatic_test_psig"] == 225.0
    assert lim["max_6pct_accumulation_psig"] == 159.0
    assert lim["allowed_blowdown_min_psi"] == 3.0
    assert lim["allowed_blowdown_max_psi"] == 6.0
    assert lim["allowed_reseat_min_psig"] == 144.0
    assert lim["allowed_reseat_max_psig"] == 147.0

    # Low-pressure < 67 psig minimum 2 psi blowdown floor
    lp = asme_boiler_safety_limits(15.0)
    assert lp["steam_classification"] == "LOW_PRESSURE (<= 15 psig)"
    assert lp["allowed_blowdown_min_psi"] == 2.0
    assert lp["allowed_blowdown_max_psi"] == 2.0


def test_v140_nfpa25_career_finder_and_fdny_s13_f03_f07():
    from python import (
        fdny_s13_f03_f07_code_checker,
        nfpa25_sprinkler_pump_and_s12_fdc,
        us_trade_career_license_finder,
    )

    n25 = nfpa25_sprinkler_pump_and_s12_fdc(
        baseline_residual_psi=100,
        current_residual_psi=88,
        pump_rated_psi=100,
        pump_churn_psi=138,
        pump_150_flow_psi=68,
        fdc_color="yellow",
        itm_component="dry_pipe_trip",
    )
    assert n25["main_drain_check"]["exceeds_10pct_investigation_threshold"] is True
    assert n25["main_drain_check"]["drop_pct"] == 12.0
    assert n25["fire_pump_curve_check"]["churn_compliant"] is True
    assert n25["fire_pump_curve_check"]["flow_150_compliant"] is True
    assert "Combination" in n25["nyc_local_law_58_fdc"]
    assert "60-sec" in n25["nfpa25_itm_reference"]["test"]

    roles = us_trade_career_license_finder("NYC building superintendent", "NYC")
    assert roles["total_matches"] >= 1
    first_creds = " ".join(roles["matched_profiles"][0]["required_credentials"])
    assert "FDNY S-12" in first_creds
    assert "FDNY S-13" in first_creds
    assert "FDNY S-95" in first_creds

    fdny = fdny_s13_f03_f07_code_checker(
        building_height_ft=350,
        pressure_tank_psig=65,
        gravity_tank_temp_f=38,
        is_combined_sprinkler_standpipe=True,
        is_indoor_assembly=True,
        occupant_count=120,
        drill_occupancy_type="hospital_i2",
        annual_fep_sessions=3,
    )
    assert "S-14" in fdny["s13_standpipe_check"]["required_standpipe_cof"]
    assert fdny["s13_standpipe_check"]["pressure_tank_compliant"] is False
    assert fdny["s13_standpipe_check"]["gravity_tank_freeze_violation"] is True
    assert "MFSPC" in fdny["s13_standpipe_check"]["repair_authority"]
    assert "F-03 required" in fdny["f03_f04_assembly_check"]["required_assembly_cof"]
    assert "Day 3" in fdny["f07_w07_drill_check"]["drill_schedule_rule"]
    assert fdny["f07_w07_drill_check"]["max_computerized_fep_sessions"] == 1
