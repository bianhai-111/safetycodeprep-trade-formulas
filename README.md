# SafetyCodePrep U.S. Trade Licensing Engineering Formulas & Official 2026 Authority Index

[![SafetyCodePrep MCP connector](https://glama.ai/mcp/connectors/com.safetycodeprep/safety-code-prep-engineering-formulas/badges/score.svg)](https://glama.ai/mcp/connectors/com.safetycodeprep/safety-code-prep-engineering-formulas)

> **FTC & Non-Affiliation Disclaimer:** This open-source library and dataset is an **independent educational and engineering reference** maintained by [SafetyCodePrep (`safetycodeprep.com`)](https://safetycodeprep.com). It is **NOT affiliated with, endorsed by, sponsored by, or officially connected to** the New York City Fire Department (FDNY), New Jersey Department of Labor (NJDOL), Minnesota Department of Labor and Industry (MN DLI), Massachusetts Department of Fire Services (MA DFS), ASME, ASHRAE, or the Refrigerating Engineers & Technicians Association (RETA). Always verify current codes, study booklets, and exam fees directly with the issuing authority before applying or operating pressurized equipment.

**Deterministic, zero-hallucination Python & Node ESM engineering formulas (zero external dependencies) plus a verified 2026 `.gov` / RETA authority dataset for U.S. fire safety, stationary boiler, and industrial ammonia refrigeration licensing exams.**

- **Interactive Browser Calculators (Free, Zero Login):**
  - [R-717 Ammonia P-T, Superheat & Wet-Compression Calculator](https://safetycodeprep.com/tools/ammonia-r717-pt-superheat-calculator/)
  - [R-717 Absolute Compression Ratio Calculator (PSIG → PSIA Trap Checker)](https://safetycodeprep.com/tools/ammonia-compression-ratio-calculator/)
  - [ASME Bottom Blowdown Valve Sequence Simulator](https://safetycodeprep.com/tools/asme-boiler-blowdown-simulator/)
  - [Boiler Hydrostatic Head (0.433 psi/ft) & BHP Calculator](https://safetycodeprep.com/tools/boiler-hydrostatic-head-bhp-calculator/)
  - [NYC FDNY F-01 50,000 Sq Ft Fire Guard Staffing Calculator](https://safetycodeprep.com/tools/fdny-50000-sqft-fire-guard-calculator/)
  - [NYC FDNY S-95 FACP Signal Decoder (Alarm / Supervisory / Trouble)](https://safetycodeprep.com/tools/fdny-facp-signal-decoder/)
  - [NYC FDNY F-60 / G-60 Hot Work 35-ft Clearance & 15 PSIG Acetylene Checker](https://safetycodeprep.com/tools/fdny-hot-work-clearance-checker/)
  - [NCCCO Crane Load Chart, Sling Tension & OSHA 1926.1408 Power Line Calculator](https://safetycodeprep.com/tools/crane-load-chart-sling-tension-calculator/)
  - [OSHA & ASME B30.5 Crane Hand Signals Visual Decoder & Quiz (NCCCO Signalperson)](https://safetycodeprep.com/tools/nccco-crane-hand-signals-quiz/)
  - [NICET NFPA 72 Battery Sizing (24h+5/15m ×1.20) & 2-Wire NAC Voltage Drop Calculator](https://safetycodeprep.com/tools/nicet-nfpa72-battery-voltage-drop-calculator/)
  - [NFPA 72 Smoke & Heat Detector Spacing & Table 17.6.3.5.1 Ceiling Height Calculator](https://safetycodeprep.com/tools/nfpa-72-smoke-detector-spacing-calculator/)
  - [Massachusetts 2nd Class Fireman Oral Board Simulator (M.G.L. c. 146 & 522 CMR)](https://safetycodeprep.com/tools/ma-2nd-class-fireman-oral-board-drill/)
  - [Stationary Engineer Boiler Efficiency, Factor of Evaporation (970.3) & TDS Blowdown Calculator](https://safetycodeprep.com/tools/boiler-efficiency-blowdown-cycles-calculator/)
  - [NFPA 25 ITM Frequency, Fire Pump Curve (≤140% / ≥65%), Main Drain (>10%) & FDNY S-12 FDC Calculator](https://safetycodeprep.com/tools/nfpa-25-itm-frequency-fire-pump-calculator/)
  - [NYC FDNY Career Certificate Finder & S-13 / F-03 / F-07 Drill Calculator](https://safetycodeprep.com/tools/nyc-fdny-career-certificate-finder-and-drill-calculator/)
  - [All 17 Free Trade Calculators & Simulators Directory](https://safetycodeprep.com/tools/)
- **Live Read-Only Engineering Formulas MCP Server (AI Agents · Streamable HTTP JSON-RPC 2.0):**
  - Endpoint: `https://safetycodeprep.com/mcp` (`GET` discovery · `POST` `initialize` / `tools/list` / `tools/call` · **`v1.2.0` · 10 deterministic tools** incl. `us_trade_career_license_finder`, `fdny_s13_f03_f07_code_checker` & NFPA 25 Main Drain/Fire Pump/ITM + NYC Local Law 58 S-12 FDC · zero auth · zero paid exam items)
  - Glama Connector Listing (Rated **A**): [glama.ai/mcp/connectors/com.safetycodeprep/safety-code-prep-engineering-formulas](https://glama.ai/mcp/connectors/com.safetycodeprep/safety-code-prep-engineering-formulas)
  - Markdown-Native Docs for AI Agents: send `Accept: text/markdown` to any public guide, exam, or tool page (or read [`https://safetycodeprep.com/llms.txt`](https://safetycodeprep.com/llms.txt))
- **All 20 Free Zero-Login Trade Exam Practice Tests Directory:** [https://safetycodeprep.com/exams/](https://safetycodeprep.com/exams/)
  - **New 2026 FDNY 9-COF & Water-Based Credentials Added:** [FDNY S-13 Standpipe](https://safetycodeprep.com/exams/fdny-s13/) · [FDNY F-07/W-07 Drill Conductor](https://safetycodeprep.com/exams/fdny-f07-w07/) · [FDNY F-03/F-04 Place of Assembly](https://safetycodeprep.com/exams/fdny-f03-f04/) · [FDNY F-02 Fire Guard for Shelters](https://safetycodeprep.com/exams/fdny-f02/) · [FDNY S-12 Citywide Sprinkler](https://safetycodeprep.com/exams/fdny-s12/) · [FDNY FLSD (F-89 / T-89 Fire N-85 + Non-Fire EAP Z-89)](https://safetycodeprep.com/exams/fdny-flsd/) · [NICET Water-Based ITWBS L1–2 (NFPA 25)](https://safetycodeprep.com/exams/nicet-water-based/)
- **New in `v1.4.0` (`2026-12-20`):**
  - `us_trade_career_license_finder()` / `usTradeCareerLicenseFinder()`: maps 12 U.S. blue-collar job roles + BLS SOC codes to required licensing exams, official fees, free calculators, and direct practice URLs (100% parity with live `/mcp` Tool #9).
  - `fdny_s13_f03_f07_code_checker()` / `fdnyS13F03F07CodeChecker()`: deterministic NYC Fire Code rules for S-13 (`≤300 ft`) vs. S-14 (`>300 ft`), 75 psig pressure tanks, 40°F gravity tanks, MP vs. MFSPC, F-03/F-04 Place of Assembly (`75`/`200` + `+$25` add-on), and F-07/W-07 drills (50% computerized FEP cap, hospital 3-6-3 shifts, NYS Ed Law §807) (parity with `/mcp` Tool #10).
  - `nfpa25_sprinkler_pump_and_s12_fdc()` / `nfpa25SprinklerPumpAndS12Fdc()`: NFPA 25 `>10%` main drain drop check, fire pump `≤140%` churn / `≥65%` 150%-flow curves, Local Law 58 FDC colors, and ITM frequency lookup (parity with `/mcp` Tool #8).
- **Previous Release `v1.3.0` (`2026-12-16`):**
  - `nfpa72_detector_spacing()` / `nfpa72DetectorSpacing()`: NFPA 72 Ch. 17 smooth-ceiling 30-ft / 0.7S grid sizing, Table 17.6.3.5.1 heat-detector ceiling multipliers (10–30 ft), and §17.7.3.2.4.2 beam-depth/spacing rules.
  - `asme_boiler_safety_limits()` / `asmeBoilerSafetyLimits()`: ASME BPVC Sec. I/IV & MA M.G.L. c. 146 1.5× hydrostatic test pressure, 6% accumulation limit, and 2%–4% (2 psi min) safety-valve blowdown bands.
- **Free 25-Question Full-Length Video Walkthroughs (YouTube `@SafetyCodePrep`):**
  - [FDNY F-01 Fire Guard 25-Question Practice Test (2026)](https://www.youtube.com/watch?v=L6fCTCPm3z4)
  - [FDNY S-95 Fire Alarm Supervision 25-Question Practice Test (2026)](https://www.youtube.com/watch?v=x8lbS-5yEXI)
  - [FDNY F-60 / G-60 Torch Watch & Hot Work 25-Question Practice Test (2026)](https://www.youtube.com/watch?v=61O4oLZCDI8)
  - [NJ Black Seal Boiler License 25-Question Practice Test (2026)](https://www.youtube.com/watch?v=OYRV1w20Bdc)
  - [MN Special Boiler License 25-Question Practice Test (2026)](https://www.youtube.com/watch?v=HR2hfkEphic)
  - [MA 2nd Class Fireman Boiler & Oral Board 25-Question Practice Test (2026)](https://www.youtube.com/watch?v=ZH2wc-v751k)
  - [RETA CARO Ammonia Refrigeration 25-Question Practice Test (2026)](https://www.youtube.com/watch?v=5A4YkMEvDi4)
  - [RETA CIRO Industrial Refrigeration 25-Question Practice Test (2026)](https://www.youtube.com/watch?v=nkee_BSfj68)
  - [NCCCO Mobile Crane Core & TLL Load Charts 25-Question Practice Test (2026)](https://www.youtube.com/watch?v=wiLdX1ezwAA)
  - [NICET Fire Alarm Systems Level 1 & 2 (NFPA 72 / NEC 760) 25-Question Practice Test (2026)](https://www.youtube.com/watch?v=5oHuCUogxfg)
  - [US Stationary Engineer & NIULPE Boiler License 25-Question Practice Test (2026)](https://www.youtube.com/watch?v=7Ewbvb3DbSA)
  - [NCCCO Rigger Level 1 & 2 (ASME B30.9 Rigging & Sling Angles) 25-Question Practice Test (2026)](https://www.youtube.com/watch?v=r_wNdO8tKww)
  - [NCCCO Signalperson Hand & Voice Signals (ASME B30.5) 25-Question Practice Test (2026)](https://www.youtube.com/watch?v=NFgdVddpV3o)
  - [NYC FDNY F-02 Fire Guard for Shelters 25-Question Practice Test (2026)](https://www.youtube.com/watch?v=XekG1NDU-Uc)
  - [NYC FDNY S-12 Citywide Sprinkler Systems (Local Law 58) 25-Question Practice Test (2026)](https://www.youtube.com/watch?v=D3mpRXTDdWc)
  - [Live Demo: NCCCO Crane Load Chart, Sling Tension & OSHA Table A Calculator](https://www.youtube.com/watch?v=pSnBYliXth4)
  - [Live Demo: NICET NFPA 72 Battery Sizing & 20.4V NAC Voltage Drop Calculator](https://www.youtube.com/watch?v=oOo6cfXq3m0)
  - [Live Demo: ASME Steam Boiler Bottom Blowdown Valve Simulator](https://www.youtube.com/watch?v=Z25d0SJ3JWI)
  - [Live Demo: R-717 Anhydrous Ammonia P-T Table & Superheat Calculator](https://www.youtube.com/watch?v=BuaGXbQhjnQ)
- **Free 0-Login Diagnostic Exams & Study Guides:** [https://safetycodeprep.com](https://safetycodeprep.com)

---

## Quick Start (Zero Dependencies)

### Python 3

```python
from python.trade_formulas import (
    r717_suction_superheat,
    compression_ratio,
    validate_asme_blowdown_sequence,
    fdny_fire_guard_count,
)

# 1. R-717 suction superheat (< 5 F triggers wet compression alarm)
print(r717_suction_superheat(suction_pressure_psig=15.72, actual_suction_temp_f=3.5))
# -> wet_compression_alarm: True, status: 'WET_COMPRESSION_ALARM'

# 2. Absolute compression ratio (prevents raw-PSIG division exam trap)
print(compression_ratio(suction_psig=15.7, discharge_psig=180.0))
# -> absolute_ratio: 6.4 (vs. wrong raw-PSIG ratio 11.46)

# 3. ASME bottom blowdown valve sequence validator
print(validate_asme_blowdown_sequence(["open_quick", "open_slow", "close_slow", "close_quick"]))
# -> valid: True, water_hammer_alarm: False

# 4. NYC FDNY F-01 50,000 sq ft fire guard staffing
print(fdny_fire_guard_count(125000))
# -> fire_guards_required: 3
```

### Node.js (ESM · Node 18+)

```js
import {
  r717SatPressure,
  boilerHydrostaticPsi,
  safetyValveBlowdownPct,
  fdnyCheckAcetylenePressure,
} from "./js/trade_formulas.mjs";

console.log(r717SatPressure(86));              // { temp_f: 86, psia: 169.2, psig: 154.5, ... }
console.log(boilerHydrostaticPsi(100));        // 43.3 psi
console.log(safetyValveBlowdownPct(150, 144)); // { blowdown_psi: 6, blowdown_pct: 4, ... }
console.log(fdnyCheckAcetylenePressure(18));   // { compliant: false, explosion_hazard: true, ... }
```

---

## U.S. Job Role -> Required Trade Licensing Exam Matrix (2026)

| Job Title | BLS SOC | Required Credential(s) | Free Zero-Login Practice & Tools |
| :--- | :--- | :--- | :--- |
| **NYC Building Superintendent** | `49-9071 / 47-2152` | FDNY S-12 Sprinkler + S-13 Standpipe + S-95 Fire Alarm | [S-12](https://safetycodeprep.com/exams/fdny-s12/) · [S-13](https://safetycodeprep.com/exams/fdny-s13/) · [S-95](https://safetycodeprep.com/exams/fdny-s95/) |
| **NYC Theater, Nightclub & Event Safety Staff** | `39-3031 / 33-9032` | FDNY F-03 Indoor PA (≥75) / F-04 TPA (≥200) | [F-03 / F-04](https://safetycodeprep.com/exams/fdny-f03-f04/) |
| **NYC School, Office, Hotel & Hospital Drill Coordinator** | `11-9199 / 29-9011` | FDNY F-07 (premises) / W-07 (citywide) Drill Conductor | [F-07 / W-07](https://safetycodeprep.com/exams/fdny-f07-w07/) |
| **NYC Homeless Shelter Fire Guard** | `33-9032` | FDNY F-02 Fire Guard for Shelters | [F-02](https://safetycodeprep.com/exams/fdny-f02/) |
| **NYC High-Rise Fire & Life Safety Director** | `11-9199 / 33-1021` | FDNY FLSD F-89 / T-89 (N-85 + Z-89) | [FLSD](https://safetycodeprep.com/exams/fdny-flsd/) |
| **NYC Welder, Roofer, Plumber & Hot Work Watch** | `51-4121 / 47-2181` | FDNY F-60 Fire Guard / G-60 Torch Operator | [F-60 / G-60](https://safetycodeprep.com/exams/fdny-f60-g60/) |
| **NYC Impairment Fire Guard** | `33-9032` | FDNY F-01 Citywide Fire Guard for Impairment | [F-01](https://safetycodeprep.com/exams/fdny-f01/) |
| **Commercial Fire Sprinkler Inspector (NFPA 25)** | `47-2152 / 49-9099` | NICET ITWBS L1–2 (excl. NFPA 13 Layout) | [NICET Water-Based](https://safetycodeprep.com/exams/nicet-water-based/) |
| **Fire Alarm Systems Technician (NFPA 72)** | `49-2098` | NICET FAS L1–2 | [NICET Fire Alarm](https://safetycodeprep.com/exams/nicet-fire-alarm/) |
| **Boiler Operator & Stationary Engineer** | `51-8021` | NJ Black Seal · US Stationary / NIULPE · MA · MN | [NJ Black Seal](https://safetycodeprep.com/exams/nj-black-seal/) · [Stationary](https://safetycodeprep.com/exams/stationary-engineer/) |
| **Mobile Crane Operator** | `53-7021` | NCCCO Mobile Crane (Core + TLL / TSS) | [Mobile Crane](https://safetycodeprep.com/exams/nccco-mobile-crane/) |
| **Commercial Crane Rigger & Signalperson** | `49-9096 / 47-2061` | NCCCO Rigger L1–2 · Qualified Signalperson | [Rigger](https://safetycodeprep.com/exams/nccco-rigger/) · [Signalperson](https://safetycodeprep.com/exams/nccco-signalperson/) |

---

## Engineering Formula Quick-Reference Cheat Sheet

### 1. Industrial Ammonia R-717 (RETA CARO & CIRO)

| Calculation | Deterministic Formula | Exam Safety / Trap Rule |
| :--- | :--- | :--- |
| **Absolute Pressure (PSIA)** | $\text{PSIA} = \text{PSIG} + 14.7$ | Always convert **both** suction & discharge to PSIA before dividing |
| **Absolute Compression Ratio** | $CR = \dfrac{\text{Discharge PSIG} + 14.7}{\text{Suction PSIG} + 14.7}$ | Dividing raw PSIG directly (`180 / 15.7 = 11.46` vs. true `6.40`) is the #1 CARO/CIRO trap |
| **R-717 Normal Boiling Point** | $-28.0^\circ\text{F}$ at $0.0\text{ psig}$ ($14.7\text{ psia}$) | Below $-28^\circ\text{F}$ operates in vacuum ($\text{in. Hg vac} = (14.7 - \text{PSIA}) \times 2.036$) |
| **Suction Superheat** | $\text{SH} = T_{\text{actual suction}} - T_{\text{sat}}(P_{\text{suction}})$ | **`< 5.0°F` triggers Wet Compression / Liquid Slugging Alarm** |
| **Liquid Subcooling** | $\text{SC} = T_{\text{sat}}(P_{\text{condensing}}) - T_{\text{actual liquid}}$ | `<= 0°F` signals flash gas risk ahead of expansion valves |

### 2. ASME Steam & Hot Water Boilers (NJ Black Seal · MN · MA)

| Calculation | Deterministic Formula | Governing Exam Rule |
| :--- | :--- | :--- |
| **Hydrostatic Head (PSI)** | $\text{PSI} = \text{Height (ft)} \times 0.433$ | Standard water column factor (`0.433 psi/ft`) |
| **Water Column Height (ft)** | $\text{Feet} = \text{PSI} \times 2.31$ | Inverse head factor (`2.31 ft/psi`) |
| **Boiler Horsepower (BHP)** | $\text{BHP} = \dfrac{\text{lb/hr steam}}{34.5} = \dfrac{\text{BTU/hr}}{33,475}$ | Evaporation from & at $212^\circ\text{F}$ |
| **Safety Valve Blowdown %** | $\text{Blowdown \%} = \dfrac{P_{\text{set}} - P_{\text{reseat}}}{P_{\text{set}}} \times 100$ | Typical ASME Sec. I power boiler range: `2%–4%` |
| **Bottom Blowdown Sequence** | `open_quick -> open_slow -> close_slow -> close_quick` | **"Quick-Open First, Slow-Close First"** — closing Quick-Opening first causes severe water hammer |

### 3. NYC FDNY Certificate of Fitness (F-01 · S-95 · F-60 · G-60)

| Rule / Check | Exact NYC Fire Code Threshold | Reference |
| :--- | :--- | :--- |
| **F-01 Fire Guard Staffing** | $\lceil \text{Affected Sq Ft} / 50,000 \rceil$ | NYC FC § 901.7 (1 guard per 50,000 sq ft or fraction thereof) |
| **F-01 Impairment Discs & Tag** | **White** FDC disc = complete outage · **Blue** FDC disc = partial outage · **Red** tag = main control valve | NYC FC § 901.7 |
| **F-60 / G-60 Hot Work Clearance** | Minimum **35 ft** from combustibles (or approved shielding + fire watch) | NYC FC Ch. 35 (plus `2-A:20-B:C` extinguisher within `30 ft`, `30-min` post-work watch) |
| **G-60 Acetylene Limit** | **15 psig** absolute maximum operating gauge pressure | NYC FC Ch. 35 / NFPA 51B (explosive decomposition hazard above 15 psig) |

---

### 4. Nationwide Crane & Rigging (NCCCO Mobile Crane · Rigger · Signalperson) — *New in `v1.2.0`*

| Calculation | Deterministic Formula | Exam Safety / Trap Rule |
| :--- | :--- | :--- |
| **Net Load Chart Capacity** | $\text{Net} = \text{Gross Chart} - \sum \text{Deductions}$ | Deduct main block, headache ball, stowed jib, spreader bar & rigging; never interpolate between radii |
| **2-Leg Sling Tension ($L/H$)** | $T_{\text{leg}} = \dfrac{\text{Load}}{2} \times \dfrac{L}{H}$ | At $30^\circ$ horizontal angle, $L/H = 2.00\times$ (each leg carries **100%** of load weight; ASME B30.9 warns against $<30^\circ$) |
| **OSHA 1926.1408 Table A** | $\le 50\text{ kV}: 10\text{ ft}$ · $50\text{–}200\text{ kV}: 15\text{ ft}$ · $200\text{–}350\text{ kV}: 20\text{ ft}$ | Unknown power-line voltage mandates **20 ft** minimum clearance by default |

### 5. NICET Fire Alarm Systems Level I & II (NFPA 72 & NEC Ch. 9 Table 8) — *New in `v1.2.0`*

| Calculation | Deterministic Formula | Exam Safety / Trap Rule |
| :--- | :--- | :--- |
| **NFPA 72 Battery Sizing** | $\text{Ah} = (I_{\text{stby}} \cdot T_{\text{stby}} + I_{\text{alm}} \cdot \tfrac{T_{\text{alm}}}{60}) \times 1.20$ | Standard: 24h standby + 5 min alarm (15 min EVACS), round up to next standard SLA size |
| **2-Wire NAC Voltage Drop** | $V_{\text{drop}} = 2 \times \tfrac{L_{\text{one-way}}}{1000} \times R_{\Omega/\text{kft}} \times I_{\text{total}}$ | Start at **20.4 V** regulated secondary battery output (NOT nominal 24 V!) and keep end-of-line $\ge 16.0\text{ V}$ |

### 6. US Stationary Engineer (NIULPE & Municipal Boiler Boards) — *New in `v1.2.0`*

| Calculation | Deterministic Formula | Exam Safety / Trap Rule |
| :--- | :--- | :--- |
| **Factor of Evaporation (FE)** | $\text{FE} = \dfrac{h_{\text{steam}} - (T_{\text{fw}} - 32)}{970.3}$ | $970.3\text{ BTU/lb}$ is latent heat of vaporization from & at $212^\circ\text{F}$ |
| **Boiler TDS Blowdown Rate** | $C = \dfrac{\text{TDS}_{\text{boiler}}}{\text{TDS}_{\text{makeup}}},\quad B = \dfrac{S}{C - 1}$ | Computes continuous blowdown $\text{lb/hr}$ required to hold target boiler water TDS cycles |

---

## Verified 2026 Official Exam Authorities (`data/official_authorities.json`)

| Credential | Issuing Authority | Format & Limits | Pass Score | 2026 Official Fee | Free Study & Practice |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **FDNY F-01 / S-95 / F-60 / G-60** | [NYC FDNY (`nyc.gov`)](https://www.nyc.gov/site/fdny/business/all-certifications/certificates-of-fitness.page) | Closed-book CBT at 9 MetroTech (20–35 Qs, 30–53 min) | **70%** | **$25** exam / $15 3-yr renewal | [F-01](https://safetycodeprep.com/exams/fdny-f01/) · [S-95](https://safetycodeprep.com/exams/fdny-s95/) · [F-60/G-60](https://safetycodeprep.com/exams/fdny-f60-g60/) |
| **NJ Black Seal** | [NJDOL (`nj.gov`)](https://www.nj.gov/labor/safetyandhealth/programs-services/boiler-pressure-vessel-compliance/) | In-person **paper MCQ** (`>100 HP` low-pressure trigger, 50 Qs, 120 min) | **65%** | **$200** | [NJ Black Seal Prep](https://safetycodeprep.com/exams/nj-black-seal/) |
| **MN Boiler (Special)** | [MN DLI (`dli.mn.gov`)](https://www.dli.mn.gov/workers/boiler-engineer/licensing-boiler-engineer) | 50 Qs, **150 min** (2.5 hrs) | **70%** | **$50** exam + **$20** 2-yr license | [MN Boiler Prep](https://safetycodeprep.com/exams/mn-boiler-license/) |
| **MA 2nd Class Fireman** | [MA DFS (`mass.gov`)](https://www.mass.gov/info-details/boiler-pressure-vessel-program-licensing-exams) | 50 Qs written (**up to 4 hrs**) **+ Oral Board** | **70%** | **$100** (Form BPV-010) | [MA 2nd Fireman Prep](https://safetycodeprep.com/exams/ma-fireman-boiler/) |
| **RETA CARO** | [RETA (`reta.com`)](https://www.reta.com/page/CARO) | Kryterion CBT (110 Qs / 100 scored, 180 min) | **70%** | **$570** member / **$865** non-member ($380/$580 retest) | [RETA CARO Prep](https://safetycodeprep.com/exams/reta-caro/) |
| **RETA CIRO** | [RETA (`reta.com`)](https://www.reta.com/page/CIRO) | Kryterion CBT (135 Qs / 125 scored, 180 min) | **70%** | **$570** member / **$865** non-member ($380/$580 retest) | [RETA CIRO Prep](https://safetycodeprep.com/exams/reta-ciro/) |
| **NICET Fire Alarm (L1–2)** | [NICET (`nicet.org`)](https://www.nicet.org/certification-programs/electrical-and-mechanical-systems/fire-alarm-systems/) | Pearson VUE Open-Book CBT (85–110 Qs, 110–130 min) | **70% scaled** | **~$240** (L1) / **~$315** (L2) | [NICET Fire Alarm Prep](https://safetycodeprep.com/exams/nicet-fire-alarm/) |
| **US Stationary Engineer** | [NIULPE](https://niulpe.org/) / State & City Boards | Closed-book Steam & Plant Operations (75 Q sim, 150 min) | **70%** | **$50–$200+** (board varies) | [Stationary Engineer Prep](https://safetycodeprep.com/exams/stationary-engineer/) |
| **NCCCO Crane & Rigging** | [NCCCO (`nccco.org`)](https://www.nccco.org/) | Written Core (90Q/90m) + Spec. (26Q/60m) + Practical | **70% scaled** | **~$205–$290+** written + practical | [Mobile Crane](https://safetycodeprep.com/exams/nccco-mobile-crane/) · [Rigger](https://safetycodeprep.com/exams/nccco-rigger/) · [Signalperson](https://safetycodeprep.com/exams/nccco-signalperson/) |

---

## Running Bilingual Tests (Python & Node)

```bash
# Python unit tests
pytest -v

# Node.js built-in test runner (Node 18+)
node --test
```

## Live MCP Server for AI Agents (`https://safetycodeprep.com/mcp`)

AI agents (Claude Desktop, Cursor, ChatGPT MCP clients, or custom scripts) can invoke all **10 deterministic trade-code & job-role routing tools (`v1.2.0`)** directly over **MCP Streamable HTTP (JSON-RPC 2.0)** with zero API key:

```bash
# 1. Discover available engineering tools
curl -s https://safetycodeprep.com/mcp

# 2. Call NCCCO crane load-chart, 2-leg L/H sling tension & OSHA 1926.1408 Table A clearance
curl -s -X POST https://safetycodeprep.com/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"nccco_crane_load_chart_and_sling_tension","arguments":{"gross_capacity_lb":30000,"deductions_lb":3200,"load_weight_lb":22000,"sling_angle_deg":45,"power_line_kv":138}}}'
```

---

## Standalone MIT CLI Gists
- **RETA R-717 Ammonia P-T, PSIA & Superheat:** [gist.github.com/bianhai-111/503786c1af1f304c99404f56e27b9947](https://gist.github.com/bianhai-111/503786c1af1f304c99404f56e27b9947)
- **NCCCO Load Chart, Sling Tension L/H & OSHA 1926.1408:** [gist.github.com/bianhai-111/012a67c0ab342f01ad3113b451ab32aa](https://gist.github.com/bianhai-111/012a67c0ab342f01ad3113b451ab32aa)
- **NICET NFPA 72 Battery Sizing & 20.4V NAC Voltage Drop:** [gist.github.com/bianhai-111/ec1c59849b9c864b24c6d348bf7e3fe1](https://gist.github.com/bianhai-111/ec1c59849b9c864b24c6d348bf7e3fe1)
- **US Stationary Engineer FE (970.3), TDS Blowdown & Pump NPSH:** [gist.github.com/bianhai-111/151a0cf6a91c6cc545b1d523cf8e34ba](https://gist.github.com/bianhai-111/151a0cf6a91c6cc545b1d523cf8e34ba)
- **NFPA 25 Fire Pump Curve, Pitot Flow, Main Drain (>10%) & FDNY S-12 FDC:** [gist.github.com/bianhai-111/7defff825a4bf20003092125ac405409](https://gist.github.com/bianhai-111/7defff825a4bf20003092125ac405409)
- **FDNY S-13 Standpipe, F-03/F-04 Place of Assembly, F-07/W-07 Drills & US Job-Role License Finder:** [gist.github.com/bianhai-111/652a810f9754113c19e784894f78de3b](https://gist.github.com/bianhai-111/652a810f9754113c19e784894f78de3b)
- **FDNY F-02 Lithium-Ion Hazard Triage & NYC Building Super COF Matrix:** [gist.github.com/bianhai-111/5e6b6d9209a0c7f62a924ebd102c00d7](https://gist.github.com/bianhai-111/5e6b6d9209a0c7f62a924ebd102c00d7)

---

## Free Interactive Tools & Deep Guides on SafetyCodePrep

- **Boiler Bottom Blowdown Simulator & R-717 Ammonia P-T Calculator:** [https://safetycodeprep.com/tools/boiler-blowdown-ammonia-pt/](https://safetycodeprep.com/tools/boiler-blowdown-ammonia-pt/)
- **FDNY COF Red-Line Numerics Quick Checker:** [https://safetycodeprep.com/tools/fdny-cof-quick-checker/](https://safetycodeprep.com/tools/fdny-cof-quick-checker/)
- **FDNY White vs. Blue FDC Disc & 50,000 Sq Ft Guide:** [https://safetycodeprep.com/guides/fdny-impairment-discs-white-blue-red/](https://safetycodeprep.com/guides/fdny-impairment-discs-white-blue-red/)
- **ASME Bottom Blowdown Sequence & `0.433 psi/ft` Guide:** [https://safetycodeprep.com/guides/asme-bottom-blowdown-valve-sequence/](https://safetycodeprep.com/guides/asme-bottom-blowdown-valve-sequence/)
- **RETA CARO vs. CIRO 2026 Fees & R-717 Math Guide:** [https://safetycodeprep.com/guides/reta-caro-vs-ciro-ammonia-guide/](https://safetycodeprep.com/guides/reta-caro-vs-ciro-ammonia-guide/)
- **FDNY F-60 / G-60 Hot Work 35-Foot Rule & 15 PSIG Acetylene Guide:** [https://safetycodeprep.com/guides/fdny-f60-g60-fire-guard-torch-study-guide-and-35-foot-rule/](https://safetycodeprep.com/guides/fdny-f60-g60-fire-guard-torch-study-guide-and-35-foot-rule/)
- **Engineering Architecture Write-up (DEV Community):** [Open-Sourcing Trade Exam Math in Python & Node: R-717 Ammonia P-T, PSIA Ratios & ASME Blowdown State Machines](https://dev.to/bianhai/open-sourcing-trade-exam-math-in-python-node-r-717-ammonia-p-t-psia-ratios-asme-blowdown-38ic)
- **Engineering Architecture Write-up #2 (DEV Community — `v1.2.0`):** [Open-Sourcing Crane Load Chart Deductions, Sling Angle L/H Math & NFPA 72 Voltage Drop in Python & Node](https://dev.to/bianhai/open-sourcing-crane-load-chart-deductions-sling-angle-lh-math-nfpa-72-voltage-drop-in-python--4id9)

---

## License

Released under the [MIT License](LICENSE) — Copyright (c) 2026 `bianhai-111` / SafetyCodePrep.
