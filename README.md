# SafetyCodePrep U.S. Trade Licensing Engineering Formulas & Official 2026 Authority Index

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
- **Free 25-Question Full-Length Video Walkthroughs (YouTube `@SafetyCodePrep`):**
  - [FDNY F-01 Fire Guard 25-Question Practice Test (2026)](https://www.youtube.com/watch?v=L6fCTCPm3z4)
  - [NJ Black Seal Boiler License 25-Question Practice Test (2026)](https://www.youtube.com/watch?v=OYRV1w20Bdc)
  - [RETA CARO Ammonia Refrigeration 25-Question Practice Test (2026)](https://www.youtube.com/watch?v=5A4YkMEvDi4)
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

## Verified 2026 Official Exam Authorities (`data/official_authorities.json`)

| Credential | Issuing Authority | Format & Limits | Pass Score | 2026 Official Fee | Free Study & Practice |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **FDNY F-01 / S-95 / F-60 / G-60** | [NYC FDNY (`nyc.gov`)](https://www.nyc.gov/site/fdny/business/all-certifications/certificates-of-fitness.page) | Closed-book CBT at 9 MetroTech (20–35 Qs, 30–53 min) | **70%** | **$25** exam / $15 3-yr renewal | [F-01](https://safetycodeprep.com/exams/fdny-f01/) · [S-95](https://safetycodeprep.com/exams/fdny-s95/) · [F-60/G-60](https://safetycodeprep.com/exams/fdny-f60-g60/) |
| **NJ Black Seal** | [NJDOL (`nj.gov`)](https://www.nj.gov/labor/safetyandhealth/programs-services/boiler-pressure-vessel-compliance/) | In-person **paper MCQ** (`>100 HP` low-pressure trigger, 50 Qs, 120 min) | **65%** | **$200** | [NJ Black Seal Prep](https://safetycodeprep.com/exams/nj-black-seal/) |
| **MN Boiler (Special)** | [MN DLI (`dli.mn.gov`)](https://www.dli.mn.gov/workers/boiler-engineer/licensing-boiler-engineer) | 50 Qs, **150 min** (2.5 hrs) | **70%** | **$50** exam + **$20** 2-yr license | [MN Boiler Prep](https://safetycodeprep.com/exams/mn-boiler-license/) |
| **MA 2nd Class Fireman** | [MA DFS (`mass.gov`)](https://www.mass.gov/info-details/boiler-pressure-vessel-program-licensing-exams) | 50 Qs written (**up to 4 hrs**) **+ Oral Board** | **70%** | **$100** (Form BPV-010) | [MA 2nd Fireman Prep](https://safetycodeprep.com/exams/ma-fireman-boiler/) |
| **RETA CARO** | [RETA (`reta.com`)](https://www.reta.com/page/CARO) | Kryterion CBT (110 Qs / 100 scored, 180 min) | **70%** | **$570** member / **$865** non-member ($380/$580 retest) | [RETA CARO Prep](https://safetycodeprep.com/exams/reta-caro/) |
| **RETA CIRO** | [RETA (`reta.com`)](https://www.reta.com/page/CIRO) | Kryterion CBT (135 Qs / 125 scored, 180 min) | **70%** | **$570** member / **$865** non-member ($380/$580 retest) | [RETA CIRO Prep](https://safetycodeprep.com/exams/reta-ciro/) |

---

## Running Bilingual Tests (Python & Node)

```bash
# Python unit tests
pytest -v

# Node.js built-in test runner (Node 18+)
node --test
```

---

## Free Interactive Tools & Deep Guides on SafetyCodePrep

- **Boiler Bottom Blowdown Simulator & R-717 Ammonia P-T Calculator:** [https://safetycodeprep.com/tools/boiler-blowdown-ammonia-pt/](https://safetycodeprep.com/tools/boiler-blowdown-ammonia-pt/)
- **FDNY COF Red-Line Numerics Quick Checker:** [https://safetycodeprep.com/tools/fdny-cof-quick-checker/](https://safetycodeprep.com/tools/fdny-cof-quick-checker/)
- **FDNY White vs. Blue FDC Disc & 50,000 Sq Ft Guide:** [https://safetycodeprep.com/guides/fdny-impairment-discs-white-blue-red/](https://safetycodeprep.com/guides/fdny-impairment-discs-white-blue-red/)
- **ASME Bottom Blowdown Sequence & `0.433 psi/ft` Guide:** [https://safetycodeprep.com/guides/asme-bottom-blowdown-valve-sequence/](https://safetycodeprep.com/guides/asme-bottom-blowdown-valve-sequence/)
- **RETA CARO vs. CIRO 2026 Fees & R-717 Math Guide:** [https://safetycodeprep.com/guides/reta-caro-vs-ciro-ammonia-guide/](https://safetycodeprep.com/guides/reta-caro-vs-ciro-ammonia-guide/)
- **FDNY F-60 / G-60 Hot Work 35-Foot Rule & 15 PSIG Acetylene Guide:** [https://safetycodeprep.com/guides/fdny-f60-g60-fire-guard-torch-study-guide-and-35-foot-rule/](https://safetycodeprep.com/guides/fdny-f60-g60-fire-guard-torch-study-guide-and-35-foot-rule/)
- **Engineering Architecture Write-up (DEV Community):** [Open-Sourcing Trade Exam Math in Python & Node: R-717 Ammonia P-T, PSIA Ratios & ASME Blowdown State Machines](https://dev.to/bianhai/open-sourcing-trade-exam-math-in-python-node-r-717-ammonia-p-t-psia-ratios-asme-blowdown-38ic)

---

## License

Released under the [MIT License](LICENSE) — Copyright (c) 2026 `bianhai-111` / SafetyCodePrep.
