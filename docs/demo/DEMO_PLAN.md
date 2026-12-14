# Data360 Mashreq Demo Plan

Business-centric runbook for the Virtusa Data360 + Context Layer simulation of the Mashreq Bank treasury RFP. Numbers and screens below were verified against a live `make demo` on the integration branch (as-of **2026-12-14T00:00:00Z**). Do not claim features that are not in the running app.

**Companion deck:** `docs/demo/Data360_Mashreq_Business_Deck.pptx` (built by `docs/demo/build_business_deck.py`).

---

## 1. Audience

| Audience | Goal in the room |
|---|---|
| Mashreq treasury / risk / ALM sponsors | See four treasury decisions answered from governed gold data + policy KPs |
| Mashreq data / architecture stakeholders | See medallion, DQ/quarantine, KP review, context publish, connectors |
| Virtusa pursuit / solution leads | Map the live walkthrough to RFP Option B (Databricks + Oracle AI Database 26ai) without overselling |

**Personas available at login** (persona picker — no password UI):

| ID | Label | Landing |
|---|---|---|
| `treasury_manager` | Layla Al-Hassan — Treasury Manager | `/b/today` |
| `risk_manager` | Omar Farouk — Risk Manager | `/b/counterparty-limits` |
| `data_engineer` | Priya Nair — Data Engineer | `/e/overview` |
| `governance_lead` | James Okonkwo — Governance Lead | `/e/governance` |

---

## 2. Run-of-show (20–25 minutes)

| Min | Block | Who | Screen | Purpose |
|---|---|---|---|---|
| 0–2 | Frame the problem | Facilitator | Deck slides 1–2 | Siloed treasury sources, unharmonized IDs, fragmented PnL (RFP slides 02/04) |
| 2–4 | Target architecture | Facilitator | Deck slide 3 | Option B cloud + restricted plane; Data360 as demo of that journey |
| 4–7 | Business Today | Layla | `/b/today` | Four use-case tiles locked to ground truth |
| 7–11 | Hero UC-1 chat | Layla / Omar | `/b/ask` | Limit headroom answer + evidence / lineage / audit |
| 11–13 | Other three BI heroes | Layla | `/b/credit`, `/b/funding`, `/b/fx-pnl` | Credit refer, place overnight, −1.2M PnL attribution |
| 13–17 | Engineering journey | Priya | `/e/pipelines` → `/e/medallion` → `/e/governance` → `/e/catalog` | Messy sources → gold DPs, quarantine, DQ scorecards |
| 17–20 | KP + Context | James / Priya | `/e/knowledge` → `/e/contexts` | Policy → KP approve → published contexts |
| 20–23 | Agents / connectors / private AI | Priya | `/e/connectors` → `/e/agents` → `/e/ai` | Meet-them-where-they-are + portable agents + in-bank AI |
| 23–25 | Close | Facilitator | Deck last slides | Outcomes, rollout next steps, known demo gaps |

If time is tight: keep Today + UC-1 chat + medallion/quarantine + contexts publish story; skip agents/AI deep dive.

---

## 3. Prerequisites and run commands

### Machine

- Python 3.12+, `uv`, Node.js 20+ / npm, ~4 GB free disk under `./data`
- Optional: Docker only if you want Postgres metadata (`make core-up`) — **not required** for the demo path

### Start (canonical)

```bash
git checkout cursor/data360-integration-9b5f   # or the merged main once integrated
make demo
# seeds sources → lakehouse run-all → KP bootstrap → context publish
# starts API :8000 + UI :3000
```

| Surface | URL |
|---|---|
| API docs | http://127.0.0.1:8000/docs |
| Login | http://127.0.0.1:3000/login |
| Business Today | http://127.0.0.1:3000/b/today |
| Context chat | http://127.0.0.1:3000/b/ask |
| Engineering | http://127.0.0.1:3000/e/overview |

### Partial commands

```bash
make seed          # uv run python -m data360.demo
make lakehouse     # Bronze → Silver → Gold only
make demo-api      # API only
make demo-ui       # Next.js only
```

Stop demo processes started by `scripts/demo_up.sh`:

```bash
kill $(cat .demo_api.pid .demo_ui.pid 2>/dev/null)
```

### Pre-flight checks (30 seconds)

```bash
curl -s http://127.0.0.1:8000/api/v1/health
# expect: status ok, as_of 2026-12-14T00:00:00Z

curl -s -X POST http://127.0.0.1:8000/api/v1/chat/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"New USD 10M FX swap with Bank X: is there limit headroom?","persona_id":"treasury_manager"}'
# expect: decision "refer", utilization 0.8234, headroom 8827500.00
```

Verified live seed snapshot (post-`make demo`):

| Layer | Tables | Rows |
|---|---:|---:|
| Bronze | 26 | 4,226 |
| Silver | 17 | 6,517 |
| Gold | 32 | 8,736 |
| Quarantine | 1 | 215 |

Also: **5** approved KPs, **4** published contexts, **10** simulated connectors, **9** portable agents.

---

## 4. Click path — Business (`/b/*`)

1. Open http://127.0.0.1:3000/login → **Business** → **Treasury Manager (Layla)**.
2. **Today** (`/b/today`) — confirm Gold Lakehouse badge, as-of 14 Dec 2026, four tiles:
   - Counterparty limits — Amber — util **82.3%** — headroom **AED 8.83m**
   - Credit decisions — Amber — **7** in review — APP-5500 refer (missing employment)
   - Funding & liquidity — Ok — nostro **AED 126.25m** — LCR **1.2195** — place_overnight
   - FX daily PnL — Amber — **−AED 1.20m**
3. **Limits** (`/b/counterparty-limits`) — Bank X metrics, new-deal pre-check **Refer**, exposure chart, early warnings (80% enterprise band wins over desk 85% note).
4. **Context chat** (`/b/ask`) — select **Bank X limit headroom** scenario (or paste the hero question) → **Ask**. Expand evidence, lineage, audit / “show your work”. Note human-approval handoff for refer-band.
5. **Credit** (`/b/credit`) — hero APP-5500 refer; pipeline + policy rule hits.
6. **Funding** (`/b/funding`) — placement recommendation **Place Overnight**; maturity ladder; nostro/GL break AED 1.25m flagged but not blocking.
7. **FX PnL** (`/b/fx-pnl`) — explain-the-move waterfall; double-count suspects `FMC-FXS-PNL-DUP` / `TN-FXS-PNL-DUP`.
8. Optional: **Reports** / **Settings**; use **Switch to Engineering** for the second half.

Screenshot map: `media/demo-screenshots/01`–`06` (project store).

---

## 5. Click path — Data Engineering (`/e/*`)

1. Login as **Data Engineer (Priya)** or switch from Business.
2. **Pipelines** (`/e/pipelines`) — declarative Bronze → Silver → Gold DAG; show last **succeeded** run history. Prefer not to spam **Run all (live)** mid-demo if BI DuckDB is open (see gaps).
3. **Medallion** (`/e/medallion`) — click Bronze / Silver / Gold cards; open **Quarantine explorer** (duplicate `HERO-FXSWAP-BANKX-10M`, invalid `EUR/AED` pairs).
4. **Governance** (`/e/governance`) — overall DQ ~0.9156; scorecards; issues by table; enterprise connector badges (SIM / never_synced until Sync).
5. **Catalog** (`/e/catalog`) — certified gold DPs (`DP-LIMIT-MASTER`, `DP-TRADE-POSITIONS`, …).
6. **Knowledge** (`/e/knowledge` → Review) — open **Credit decision — personal loan**; show plain-English rules, source page, conflict note (DTI flyer); Approve flow already satisfied (all five seeded KPs are **approved**).
7. **Contexts** (`/e/contexts`) — four published contexts; walk DEFINE→…→PUBLISH strip; open Counterparty Limit Context bindings if asked.
8. **Connectors** (`/e/connectors`) — pick Informatica Axon → **Run sync** once to populate inventory (starts empty).
9. **Agents** (`/e/agents`) — Data Quality Agent allow-list; mention export targets (MCP / OpenAI tools / Google ADK / Databricks Genie / LangGraph).
10. **Private AI** (`/e/ai`) — “no data leaves the bank”; deterministic LLM default; optional Ollama; run MTM/PnL anomaly prediction.
11. **Lineage** (`/e/lineage`) — foundation-light; do not over-demo (see gaps).

Screenshot map: `07`–`15` (+ `08b`/`08c`).

---

## 6. Four use cases — hero questions and expected answers

Ground truth: `data/ground_truth/hero_scenarios.json` (also locked into BI + chat).

### UC-1 — Counterparty limit (`CTX-CPTY-LIMIT-001`)

| | |
|---|---|
| **Question** | New USD 10M FX swap with Bank X: is there limit headroom? |
| **Decision** | `refer` |
| **Utilization** | `0.8234` (82.3%) |
| **Headroom** | AED `8,827,500.00` |
| **Net exposure after** | AED `41,172,500.00` |
| **Limit** | AED `50,000,000.00` |
| **Rationale** | Utilization in enterprise refer band [80%, 100%] per `KP-CPTY-LIMIT-HEADROOM` / Counterparty Limit Framework v2. Desk note 85% must not win. |
| **KPs** | `KP-CPTY-LIMIT-HEADROOM`, `KP-CPTY-EXPOSURE-MTM-PFE`, `KP-CPTY-COLLATERAL-CSA` |
| **DPs** | `DP-LIMIT-MASTER`, `DP-TRADE-POSITIONS`, `DP-COLLATERAL-CSA`, `DP-MARKET-DATA` |
| **Intent** | `INT-PREDEAL-LIMIT-CHECK` |

### UC-2 — Credit decision (`CTX-CREDIT-DECISION-001`)

| | |
|---|---|
| **Question** | Is CUST-RET-5501 eligible for an AED 250k personal loan? |
| **Decision** | `refer` |
| **App** | `APP-5500` |
| **Bureau / internal / DTI** | 710 / 735 / 0.38 |
| **Employment** | missing → refer |
| **Rationale** | Scores and DTI pass approve band but `employment_status` missing per `KP-CREDIT-DECISION`. |
| **Intent** | `INT-PERSONAL-LOAN-UNDERWRITE` |

### UC-3 — Funding & liquidity (`CTX-FUNDING-LIQUIDITY-001`)

| | |
|---|---|
| **Question** | AED surplus at maturity — place it, hold it, or fund a gap? |
| **Action** | `place_overnight` |
| **LCR** | `1.2195` (vs buffer 1.10) |
| **Nostro** | AED `126,250,000.00` |
| **Nostro/GL break** | AED `1,250,000.00` (flag ops; does not alone block) |
| **Intent** | `INT-DAILY-FUNDING-PLAN` |

### UC-4 — FX daily PnL (`CTX-FX-DAILY-PNL-001`)

| | |
|---|---|
| **Question** | Why did USD/AED desk PnL move −1.2M AED today? |
| **Daily PnL** | AED `-1,200,000.00` |
| **Attribution** | realized `-450,000` + unrealized `-820,000` + carry `+70,000` |
| **Recon** | `break_suspected_double_count` |
| **Suspects** | `FMC-FXS-PNL-DUP`, `TN-FXS-PNL-DUP` |
| **Chat decision label** | `escalate` |
| **Intent** | `INT-EXPLAIN-PNL-MOVE` |

---

## 7. What to show — medallion / DQ / quarantine

**Story line:** messy multi-system extracts (Flexcube, FMC, MT5, TradeNet, FinIQ, Bloomberg/ICE, …) → Bronze raw → Silver harmonize + DQ → Gold certified data products; rejects land in Quarantine.

**Talking points on screen:**

- Pipelines: declarative DAG `bronze_ingest → silver_harmonize → gold_publish`.
- Medallion counts (see table in §3); Silver DQ scores on golden counterparty / trades / CSA / applications.
- Quarantine hero examples:
  - Uniqueness: duplicate `booking_key=HERO-FXSWAP-BANKX-10M` (MT5 vs FMC double book).
  - Validity: invalid pair `EUR/AED` rows.
- Governance scorecard: overall DQ **0.9156**, completeness / uniqueness / validity dimensions; HQLA encumbrance flag incompleteness is intentional messy-data drama.
- Catalog: certified DP contracts used by BI and context bindings.

---

## 8. KP review and context publish

**Knowledge (`/e/knowledge`):**

- Five seeded, **approved** KPs (live API): credit decision, exposure MTM/PFE, limit headroom, FX PnL controls, funding placement.
- Demo the Review workspace: plain-English rules, thresholds, source document side panel, conflict notes (enterprise 80% vs desk 85%; DTI flyer 0.50 superseded).
- Do **not** invent extra KP IDs on stage unless you open Conflicts / catalog search — remaining plan KP IDs may appear only via context fixture refs, not as full review cards.

**Contexts (`/e/contexts`):**

- Four **published** v1.0.0 contexts (owners: Treasury Risk, Credit Risk, Treasury ALM, FX Desk Control).
- Emphasize publish validation (bindings must resolve KP + DP attributes) and immutable version for chat runtime.
- Runtime path (shown in chat sidebar): classify intent → select published context → retrieve KP rules & DP bindings → bounded gold query → evaluate → audit.

---

## 9. Agents, connectors, private AI

| Surface | What exists (verified) | Demo tip |
|---|---|---|
| `/e/connectors` | 10 SIMULATED adapters (Axon, IDQ, Atlan, Collibra, Alation, Cloudera, Unity Catalog, Sqoop, Oracle AI Database **26ai**, Confluent CDC) | Click **Run sync** once so inventory is not empty |
| `/e/agents` | 9 YAML agents; MCP-style allow-lists; A2A orchestrate; export targets | Open Data Quality Agent — `no SQL writes`, `no shell`, `in_bank_only` |
| `/e/ai` | Deterministic LLM (default), optional Ollama, 3 local ML stubs (MTM anomaly, funding forecast, rating drift) | Read the green policy banner: no data leaves the bank |

Portability message: agents are not locked to Google Agentspace; configs export toward MCP / OpenAI tools / Google ADK / Databricks Genie / LangGraph.

---

## 10. Talking points mapped to RFP criteria

| RFP theme (slides) | Live proof in Data360 |
|---|---|
| Current landscape & problems (02, 04) | Seeded messy sources + Today / FX recon break / ID aliases for Bank X |
| Option B architecture (01) | Deck maps cloud Databricks lakehouse + Oracle 26ai restricted plane; demo is laptop stand-in |
| Treasury data mart approach (03, 05, 06) | Gold DP catalog + BI use-case pages |
| Enterprise contexts (10–12) | Four published contexts + working `/b/ask` |
| Agent AI portability (07) | `/e/agents` export + allow-lists |
| Helio / lifecycle + connectors (08, 09, 13) | Medallion + DQ + SIM connector badges |
| Private / in-bank AI | `/e/ai` residency policy + deterministic fallback |
| Governance / lineage / audit | Evidence + audit id on chat answers; governance scorecards |

---

## 11. Fallback plan

| Failure | Recovery |
|---|---|
| `make demo` / `uv` missing | Install `uv`; `export PATH="$HOME/.local/bin:$PATH"`; re-run |
| UI up but empty BI | Re-run `make seed`; confirm `/api/v1/bi/today` returns four tiles |
| Chat wrong / empty | Hit `/api/v1/chat/ask` with hero question; if fail, re-seed; use BI hero panels as verbal fallback (same numbers) |
| Live pipeline **Run all** errors (DuckDB lock) | Do not re-run live; show last **succeeded** history + medallion tables already materialised |
| Ollama unavailable | Expected — deterministic LLM is the default path |
| Projector / browser crash | Fall back to project-store screenshots `media/demo-screenshots/01`–`15` and deck embeds |
| Audience asks “is Postgres required?” | No for demo; YAML/DuckDB/Parquet path is intentional |

---

## 12. Known gaps (do not oversell)

- Postgres schemas unused on the default demo path (optional `make core-up`).
- Live Ollama optional; deterministic AI fallback is default.
- Live API shows **5** approved KPs (not the full plan list of KP-01..13); context fixtures may still reference additional KP IDs.
- `/e/lineage` remains foundation-light.
- Connector sync history starts empty until the presenter clicks **Sync**.
- Concurrent multi-process DuckDB writers unsupported — single API process is the demo model.
- Historical pipelines UI screenshot may show a failed live run from pre-fix DuckDB RW conflict; current seed last_run is **succeeded**.
- Private AI model-card copy may still mention older as-of wording for synthetic training series; hero business numbers are **2026-12-14**.
- This is a **demo / RFP simulation**, not a production banking platform.

---

## 13. Facilitator checklist

- [ ] `make demo` completed; health `as_of` = 2026-12-14
- [ ] UC-1 chat returns `refer` / `0.8234` / `8827500.00`
- [ ] Browser zoom comfortable; dark UI contrast on projector
- [ ] Deck + this plan open offline
- [ ] Screenshot folder available as backup
- [ ] Agree in advance which optional blocks (agents/AI) to cut if Q&A runs long
