from database import Trade, Position, PortfolioSnapshot, SessionLocal
from data_fetcher import get_current_price, get_previous_close
from email_notifier import send_trade_alert
from datetime import datetime

INITIAL_CASH = 50_000.0

TRADES = [
    {
        "symbol": "NVDA",
        "company": "NVIDIA Corporation",
        "market": "US",
        "sector": "Technology",
        "alloc": 0.12,
        "reasoning": """STRONG BUY — AI INFRASTRUCTURE KING
══════════════════════════════════════════

INVESTMENT THESIS
NVIDIA holds 80–85% market share in AI training and inference GPUs. The CUDA
software ecosystem — 15+ years and thousands of optimised libraries — creates
a switching cost that AMD, Intel, or any newcomer cannot replicate in under a
decade. Every hyperscaler (AWS, Azure, GCP, Oracle Cloud) is a committed
repeat customer; the wait-list for H100/H200 clusters is still measured in
quarters, not weeks.

KEY CATALYSTS
• Blackwell (B100/B200/GB200) architecture: 30× inference improvement
  over Hopper for large language models; deployments ramping in 2025
• NVIDIA NIM (Inference Microservices): software monetisation on top of
  hardware — creates a recurring-revenue layer à la Microsoft Azure
• Sovereign AI: governments (UAE, France, Japan, India) building national
  AI infrastructure = multi-billion dollar government contracts
• Physical AI / Robotics: Jetson Thor chip powers humanoid robots;
  Tesla, Figure, 1X all on NVIDIA silicon
• DGX Cloud: NVIDIA-branded cloud compute, pure SaaS margin layer

FINANCIAL SNAPSHOT
• Revenue growth: +122% YoY (data-centre alone)
• Gross margin: 74–76% (hardware + software blend)
• Forward P/E ~35× — premium, but PEG ratio < 1 given growth rate
• Free cash flow ~$32B annualised; $25B buyback authorised

TECHNICAL ANALYSIS
• Price sitting above 20/50/200-day SMAs — strong structural uptrend
• RSI ~62 — healthy momentum, room to run before overbought territory
• MACD bullish crossover confirmed on weekly chart, expanding histogram
• Higher lows + higher highs pattern intact since October 2022

RISK ASSESSMENT  (Medium-High)
• US BIS export controls to China: ~15–20% of data-centre revenue at risk
• AMD MI300X/MI400 improving, though still 2–3 generations behind CUDA
• Valuation compression risk if AI capex guidance disappoints
• TSMC supply concentration — single point of failure for leading nodes

POSITION RATIONALE
Largest conviction holding. AI is a decade-long capex cycle and NVIDIA is
the pick-and-shovel play with irreplaceable IP. 12% allocation justified.
""",
    },
    {
        "symbol": "MSFT",
        "company": "Microsoft Corporation",
        "market": "US",
        "sector": "Technology",
        "alloc": 0.10,
        "reasoning": """BUY — CLOUD + AI CONVERGENCE PLATFORM
══════════════════════════════════════════

INVESTMENT THESIS
Microsoft is the only legacy technology company that has successfully made
the transition to cloud-native AI without a stumble. Azure is #2 globally
but has been systematically taking share from AWS. The $13B OpenAI
partnership provides first-look access to the world's best frontier models,
integrated into every product from Word to Teams to GitHub.

KEY CATALYSTS
• Azure OpenAI Service: the enterprise on-ramp for GPT-4o, o1, and future
  models — already the default choice for Fortune 500 AI deployments
• GitHub Copilot: 1.8M+ paying developers, growing 35% QoQ;
  Copilot Enterprise ($39/seat) expanding ARR significantly
• Microsoft 365 Copilot ($30/user/month premium): AI in every Office app,
  massive ARPU expansion opportunity across 380M Office 365 seats
• Activision Blizzard ($69B): Call of Duty, Diablo, World of Warcraft —
  $9B revenue added; Game Pass Ultimate flywheel strengthened
• LinkedIn AI: 1B+ member platform with proprietary professional-graph
  data — strong moat for AI recruiting and skills products

FINANCIAL SNAPSHOT
• Revenue: ~$237B annualised, growing 14–17% consistently
• Operating margin: ~43% — among the highest in mega-cap tech
• Free cash flow: $80B+/year; $75B buyback + dividend aristocrat
• AAA S&P credit rating

TECHNICAL ANALYSIS
• Consolidating near all-time highs, constructive base-building
• Weekly MACD positive divergence; RSI 58 — not extended
• Institutional accumulation on-balance volume trending up
• Support at 50-day SMA has held every test in 2024-2025

RISK ASSESSMENT  (Low-Medium)
• EU Digital Markets Act: Teams bundle under antitrust scrutiny
• Google Workspace improving; Gemini integration competing in productivity
• OpenAI relationship complexity as OpenAI pursues independence
• Antitrust risk in cloud from upcoming US legislation

POSITION RATIONALE
Core defensive-growth holding. The combination of cloud, AI, productivity,
and gaming provides multiple earnings growth vectors with low binary risk.
10% of portfolio — second largest position.
""",
    },
    {
        "symbol": "LLY",
        "company": "Eli Lilly and Company",
        "market": "US",
        "sector": "Healthcare",
        "alloc": 0.10,
        "reasoning": """STRONG BUY — GLP-1 REVOLUTION LEADER
══════════════════════════════════════════

INVESTMENT THESIS
Eli Lilly's tirzepatide (Mounjaro / Zepbound) is the most effective approved
weight-loss drug in history. The dual GIP/GLP-1 mechanism achieves 22.5%
body-weight reduction vs 15.8% for semaglutide in SURMOUNT-5 head-to-head
trials. Obesity is a $4.5T annual economic burden; the GLP-1 market alone
is forecast to reach $130–150B by 2030.

KEY CATALYSTS
• SURMOUNT programme: Zepbound approved for obesity (US), cardiovascular
  outcomes data improving insurer coverage rapidly
• Orforglipron: once-daily oral GLP-1 pill — eliminates needle barrier
  and could 10× the addressable market if approved 2026
• Donanemab (Alzheimer's): 35% slowing of cognitive decline in Phase 3;
  could be the first truly disease-modifying Alzheimer's treatment
• Manufacturing: $23B capex in new sites (NC, Indiana, Germany, Ireland)
  — supply constraint resolving, inventory building
• Retatrutide (triple agonist): 24% weight loss in Phase 2 — next pipeline

FINANCIAL SNAPSHOT
• 2024 revenue guidance raised 4× during the year — execution quality
• EPS growth >60% YoY; P/E of ~50× is justified by near-term EPS ramp
• Pipeline NPV estimated at $200B+ by Street consensus
• Gross margin: 79%+ (branded pharma premium)

TECHNICAL ANALYSIS
• Breaking out of 6-month consolidation on volume
• RSI at 55 — healthy momentum, room to accelerate
• SMA 200 rising at steepest gradient in 5 years
• Accumulation/distribution line making new highs

RISK ASSESSMENT  (Medium)
• Manufacturing ramp slower than demand — competitor benefit near-term
• US Medicare drug-price negotiation risk (IRA provisions)
• Novo Nordisk + Roche + Amgen competitive pipeline 2026–2027
• CagriSema from Novo showing 22.7% weight loss — head-to-head battle

POSITION RATIONALE
Healthcare diversification + secular growth story. GLP-1 is the biggest
drug class launch in pharma history. LLY's execution track record earns 10%.
""",
    },
    {
        "symbol": "ASML",
        "company": "ASML Holding NV",
        "market": "EU",
        "sector": "Technology",
        "alloc": 0.10,
        "reasoning": """STRONG BUY — THE MOST COMPLETE MONOPOLY IN TECH
══════════════════════════════════════════════════

INVESTMENT THESIS
ASML is the ONLY company in the world that manufactures EUV (Extreme
Ultraviolet) lithography machines — the single piece of equipment that
makes 5nm, 3nm, and 2nm chips possible. Without ASML, there are no iPhones,
no AI GPUs, no cloud servers at modern performance levels. The technology
took 30+ years and $5B in R&D to develop. No competitor is within a decade.

KEY CATALYSTS
• High-NA EUV systems (EXE:5000): priced at €370M each; TSMC, Samsung,
  and Intel committed to multi-year purchase agreements
• New orders backlog: €36B+ (18+ months of revenue visibility)
• Logic + DRAM capex cycle: AI requires leading-edge DRAM (HBM3e/4);
  Samsung and SK Hynix both ordering EUV capacity expansions
• Service revenue: 30%+ of total revenue, 90%+ gross margin,
  highly recurring (maintenance contracts for installed base of 200+ tools)
• Installed base management (IBM-model): upgrade, support, refurb revenue

FINANCIAL SNAPSHOT
• Revenue guidance: €30–35B by 2025 (upgraded from prior €24–30B)
• Gross margin: 49–52% — world-class for capital equipment
• R&D spend: €3.6B/year — moat widening annually
• Dividend growth + buyback: returning €6B+ to shareholders annually
• Net cash position: €8B+

TECHNICAL ANALYSIS
• Nearing all-time highs; constructive consolidation pattern
• P/E ~34× (fair for a monopoly with 20%+ earnings CAGR)
• Volume profile shows strong institutional accumulation
• Relative strength vs peers consistently above average

RISK ASSESSMENT  (Low-Medium — the SAFEST large-cap in semiconductors)
• Netherlands/US export restrictions to China: already baked in (no EUV
  shipped to China since 2019; DUV restrictions added 2023)
• Semiconductor capex cycle: equipment is the lagging indicator — but
  AI-driven demand is creating a structurally higher baseline
• Geopolitical escalation risk (Taiwan scenario)
• Political pressure: ASML is considered critical infrastructure

POSITION RATIONALE
Best risk-adjusted return in the portfolio. Monopoly + secular growth +
fair valuation = must-own. 10% allocation, would size larger in a downturn.
""",
    },
    {
        "symbol": "AMZN",
        "company": "Amazon.com Inc",
        "market": "US",
        "sector": "Technology",
        "alloc": 0.08,
        "reasoning": """BUY — AWS DOMINANCE + ADVERTISING FLYWHEEL
════════════════════════════════════════════

INVESTMENT THESIS
Amazon is entering its highest-margin phase after a decade of infrastructure
investment. AWS (31% cloud market share) generates 60%+ of operating profit
on ~17% of revenue. The advertising business is a structural hidden gem —
$50B+ revenue, Facebook-level margins (~50%), and growing 20%+ because
Amazon's purchase-intent data is the most valuable in digital advertising.

KEY CATALYSTS
• AWS Bedrock: managed AI service; Anthropic partnership ($4B) gives
  AWS exclusive access to Claude — the strongest frontier model for
  enterprise RAG applications
• Amazon Ads: Prime Video ads launched 2024 — 200M+ ad-supported viewers,
  adds ~$3–5B incremental ad revenue per year
• AWS Trainium / Inferentia: custom AI chips reducing NVIDIA dependency
  and cutting inference costs 40% — margin expansion AND customer win
• Project Kuiper: 3,236-satellite broadband constellation — $10B+
  addressable market; first commercial sats launched 2024
• Same-day delivery in 100+ metro areas: flywheel advantage tightening

FINANCIAL SNAPSHOT
• Operating margin expanding: 5% (2022) → 11%+ (2025) — massive leverage
• AWS operating margin: 38–40%
• FCF: $50B+ annualised; balance sheet has $80B+ cash
• Forward P/E ~30× on rapidly growing EPS

TECHNICAL ANALYSIS
• Golden cross (50-day > 200-day SMA) confirmed — structural uptrend
• RSI 58 — healthy; prior overbought readings resolved during consolidation
• Relative strength vs S&P 500 improving on weekly chart
• Strong institutional buying on dips below $180

RISK ASSESSMENT  (Low-Medium)
• FTC antitrust case (retail marketplace practices)
• AWS: Azure growing faster recently; Google Cloud price war
• Alexa/hardware division cash burn
• Union activity in logistics operations

POSITION RATIONALE
Best diversified mega-cap: cloud computing, AI, advertising, logistics, and
healthcare (Amazon Pharmacy) all growing simultaneously. 8% allocation.
""",
    },
    {
        "symbol": "NVO",
        "company": "Novo Nordisk A/S",
        "market": "EU",
        "sector": "Healthcare",
        "alloc": 0.08,
        "reasoning": """BUY — OZEMPIC FIRST-MOVER + CARDIOVASCULAR DATA MOAT
══════════════════════════════════════════════════════

INVESTMENT THESIS
Novo Nordisk invented the GLP-1 drug class and has the longest clinical
track record, largest patient base, and most trusted brand in diabetes and
obesity. The SELECT cardiovascular outcomes trial (17,604 patients) proved
that semaglutide reduces major cardiovascular events by 20% in non-diabetic
obese patients — a landmark result that transformed Ozempic/Wegovy from
lifestyle drug to standard-of-care cardiovascular medicine.

KEY CATALYSTS
• SELECT trial readout: cardiovascular protection opens insurance coverage
  for 40M+ Americans who previously couldn't get Wegovy covered
• CagriSema (Cagrilintide + Semaglutide): Phase 3 data shows 22.7%
  weight loss — neck-and-neck with tirzepatide; entering market 2026
• Semaglutide renal protection: FLOW trial showed 24% reduction in
  chronic kidney disease progression — third major indication approved
• Oral semaglutide (Rybelsus): growing prescription volumes as pill
  format gains traction over injection among needle-averse patients
• Manufacturing: $6.4B investment in new Danish facilities; 2H25 supply
  catching up with demand

FINANCIAL SNAPSHOT
• Revenue: DKK 232B+ (2024 est.), growing 22–25% YoY
• Operating margin: 43%+ — among the best in global pharma
• Dividend yield: ~1.3%; consistent growth
• Semaglutide products alone represent >55% of total revenue

TECHNICAL ANALYSIS
• Pulled back 25% from ATH — creating a high-quality re-entry
• RSI at 42: approaching oversold; historically excellent buy zone
• Volume on sell-off declining — distribution not confirmed
• SMA 200 holding as support; watching for RSI < 35 for add

RISK ASSESSMENT  (Medium)
• LLY tirzepatide head-to-head superior in SURMOUNT-5 trial (primary risk)
• Manufacturing still constrained — LLY scaling faster relatively
• Danish political/EU regulatory drug pricing pressure
• Long-term biosimilar risk post-2031 patent cliff

POSITION RATIONALE
Complementary to LLY in the GLP-1 theme. Diversifies the obesity trade
across two competitors; SELECT cardiovascular data is a unique long-term
moat. 8% allocation; will add on further weakness.
""",
    },
    {
        "symbol": "TM",
        "company": "Toyota Motor Corporation",
        "market": "JP",
        "sector": "Consumer Discretionary",
        "alloc": 0.08,
        "reasoning": """BUY — WORLD'S LARGEST AUTOMAKER + HYBRID LEADERSHIP + JPY TAILWIND
══════════════════════════════════════════════════════════════════════

INVESTMENT THESIS
Toyota is the world's largest automaker by volume (10M+ vehicles/year)
and is uniquely positioned in the EV transition via hybrids — the pragmatic
middle ground between ICE and pure EV. While legacy automakers burned cash
building EV factories with weak consumer demand, Toyota hybrids (RAV4, Camry,
Corolla, Prius) generated record profitability and market share gains.

KEY CATALYSTS
• Hybrid record: 3.4M hybrid units sold in 2024 — 34% of total volume;
  hybrid market share in key markets (US, Europe) still expanding
• Solid-state battery breakthrough: Toyota claims 1,200km range,
  10-minute charge, production target 2027–2028 — genuine game-changer
• Hydrogen fuel cell: Mirai FCEV + heavy-truck hydrogen powertrain
  (Hino partnership) for commercial vehicles — govt-supported
• Weak JPY structural tailwind: at 145-155 JPY/USD, every 10-yen
  depreciation adds ~¥450B to operating profit (direct translation gain)
• Record profitability: ¥4.94 trillion net profit FY2024 — highest in
  any automaker's history

FINANCIAL SNAPSHOT
• P/E: ~8–10× — dramatically undervalued vs Western auto peers (~12–15×)
  and tech sector; pricing in excessive EV transition risk
• Dividend yield: 2.6%+ — progressive dividend policy
• ¥10T+ cash position: fortress balance sheet
• ROE: 17%+ — exceptional for an industrial company

TECHNICAL ANALYSIS (ADR: TM)
• Japanese equity market in multi-decade breakout; domestic flows strong
• TM ADR building higher lows; potential cup-and-handle forming
• Relative value vs S&P 500 improving as narrative shifts to quality/value
• Price/book < 1 on a replacement-cost basis — rare in quality industrials

RISK ASSESSMENT  (Low-Medium)
• EV disruption: if consumer adoption accelerates past Toyota's hybrid
  roadmap, the company may face catch-up costs in 2027-2030
• EU 2035 ICE ban: regulatory headwind for hybrid sales in Europe
• BYD competition in Southeast Asia and emerging markets (rapid share gains)
• JPY strengthening: BOJ normalisation could reverse currency tailwind
• Past quality/recall issues risk to reputation

POSITION RATIONALE
Defensive value + yield + currency optionality. Strong Japan equity tailwind
and massive undervaluation vs earnings power. 8% for geographic diversification.
""",
    },
    {
        "symbol": "SONY",
        "company": "Sony Group Corporation",
        "market": "JP",
        "sector": "Consumer Discretionary",
        "alloc": 0.07,
        "reasoning": """BUY — DIVERSIFIED ENTERTAINMENT IP + SEMICONDUCTOR OPTIONALITY
════════════════════════════════════════════════════════════════

INVESTMENT THESIS
Sony is the most IP-rich entertainment company in the world that the market
consistently undervalues. PlayStation (1.1B lifetime units sold), Sony Music
(30% global streaming market share), Sony Pictures (Spider-Man, Bond,
Ghostbusters), and Sony Semiconductor (50%+ of all smartphone camera sensors)
are four standalone franchise businesses bundled inside one Japanese conglomerate.

KEY CATALYSTS
• PlayStation 5: 59M+ units sold; attach rate 8.6 games/console — record
  for any Sony console; PS5 Pro (late 2024) adding premium-tier revenue
• PlayStation Network: 116M monthly active users; PS Plus has 47M
  subscribers at $60–80/year — recurring revenue stream
• Sony Music: streaming royalties growing 8–10% annually;
  scouting and development AI tools improving hit-rate economics
• Image sensors: CMOS sensors in 55%+ of smartphones; automotive
  vision (self-driving, ADAS) sensors are next growth vector
• Crunchyroll: 14M+ anime subscribers — growing adjacent to PlayStation

FINANCIAL SNAPSHOT
• Sum-of-parts valuation: PlayStation alone worth ~$80–100B;
  total market cap ~$130B = Music + Sensors + Pictures + Financial = free
• Operating margin by segment: Gaming 30–34%; Music/Film 15–18%;
  Semiconductor 12–15% (cyclic)
• Consistent dividend growth; 8× payout increase over past decade
• Conservative Japanese GAAP accounting hides true earnings power

TECHNICAL ANALYSIS (US ADR: SONY)
• Trading at notable discount to sum-of-parts — catalyst risk is upside
• Japan re-rating providing ~10–15% structural tailwind for USD investors
• Volume on up-days > down-days — accumulation signal
• RSI 54 — neutral; above all major moving averages

RISK ASSESSMENT  (Low-Medium)
• Xbox Game Pass competitive pressure; PC gaming cannibalisation
• Semiconductor cycle — image sensor demand can soften in down-cycle
• JPY strengthening would reduce ADR returns in USD terms
• Activist shareholder pressure to break up conglomerate (actually upside risk)

POSITION RATIONALE
Best-in-class entertainment IP at a conglomerate discount. Japan tailwind
+ PlayStation franchise + semiconductor growth = compelling risk/reward. 7%.
""",
    },
    {
        "symbol": "SAP",
        "company": "SAP SE",
        "market": "EU",
        "sector": "Technology",
        "alloc": 0.07,
        "reasoning": """BUY — ENTERPRISE SOFTWARE DOMINANCE + CLOUD TRANSFORMATION
════════════════════════════════════════════════════════════

INVESTMENT THESIS
SAP is the operating system for the global economy: 99% of Fortune 500
companies run SAP, plus 300,000+ customers across 190 countries managing
$87T of commerce annually. The migration from on-premise SAP ERP to
S/4HANA Cloud is the largest forced software upgrade cycle in enterprise
history — every SAP customer must migrate by 2027 (maintenance deadline).

KEY CATALYSTS
• S/4HANA migration: only 24,000 of 300,000+ customers have migrated —
  multi-year revenue visibility with 80%+ cloud gross margins
• RISE with SAP: bundled cloud migration package converting one-time
  licence fees into recurring subscription revenue; ACV growing 25%
• Joule (AI assistant): embedded across all SAP modules; uses company
  business data — context-aware AI that standalone LLMs cannot replicate
• Cloud backlog: €44B+ (24–30 months of forward cloud revenue locked)
• Restructuring: 8,000 headcount reduction (2024) funding AI investment
  — operating leverage expanding rapidly toward 2027 targets

FINANCIAL SNAPSHOT
• Cloud + software revenue: €28B+, growing 24% YoY
• Current cloud backlog: €15.4B (>100% growth in 2 years)
• Operating margin target: 30%+ by 2025 (tracking ahead)
• P/E ~35× — premium to SAP's history, but cloud re-rating justified
• DAX 40 component; institutional ownership very high

TECHNICAL ANALYSIS
• Breaking out of decade-long P/E compression as cloud story is recognised
• Price above all moving averages; 52-week high breakout confirmed
• RSI 60 — healthy; institutional flow positive
• German equities broadly re-rating from discount to fair value

RISK ASSESSMENT  (Low)
• Oracle Cloud ERP competing for greenfield and migration deals
• Workday (HCM), Salesforce (CRM) taking adjacent seats
• Macro slowdown slows IT project decisions
• Migration complexity causing some customer frustration/churn

POSITION RATIONALE
Lowest-risk position in the portfolio. Enterprise software with mandatory
upgrade cycle = predictable revenue. European tech diversification. 7%.
""",
    },
    {
        "symbol": "META",
        "company": "Meta Platforms Inc",
        "market": "US",
        "sector": "Technology",
        "alloc": 0.07,
        "reasoning": """BUY — ATTENTION MONOPOLY + AI-SUPERCHARGED ADVERTISING + AR OPTIONALITY
══════════════════════════════════════════════════════════════════════════

INVESTMENT THESIS
Meta operates the world's largest attention network: 3.2B daily active users
across Facebook, Instagram, and WhatsApp. This is an attention monopoly —
no social platform has ever displaced an incumbent at this scale. AI is
dramatically improving advertising ROI (Advantage+ showing 32% lift), creating
pricing power while simultaneously reducing ad load. The $40B AI infrastructure
investment is not a luxury — it is the engine sustaining competitive advantage.

KEY CATALYSTS
• Advantage+ AI: automated creative generation and targeting is showing
  32% better ROAS (return on ad spend) — advertisers increasing budgets
• WhatsApp Business: 200M+ businesses messaging 2.7B users; payment
  integration in India/Brazil creating the next super-app outside China
• Threads: 175M+ MAU — growing as X/Twitter alternative;
  not yet monetised = significant untapped revenue
• Llama 4 (open-source AI): 100M+ downloads/month — developer ecosystem
  moat; keeps AI talent attracted to Meta's research environment
• Ray-Ban Meta glasses: 2M+ units; spatial audio + camera + AI assistant
  in consumer wearables — first mass-market AR hardware success

FINANCIAL SNAPSHOT
• Revenue: $145B+ annualised; growing 20%+
• Operating margin: 38%+ (recovered from 22% trough in 2022)
• FCF: $52B+; $50B buyback + $2/share annual dividend initiated 2024
• No long-term debt; $65B+ cash on balance sheet

TECHNICAL ANALYSIS
• At/near all-time highs after remarkable recovery from $88 (2022 low)
• Strong RSI momentum ~65; not yet extreme; weekly chart bullish
• Buyback programme creates structural price floor near key support
• Quarterly earnings beats have been consistent catalyst for leg-ups

RISK ASSESSMENT  (Medium)
• EU Digital Services Act: expensive compliance and potential ad targeting
  restrictions (consent-based model in Europe hurting EU-revenue margins)
• US teen social media legislation risk (age verification bills)
• Apple ATT: permanently reduced mobile ad efficiency ~10–15%
• Reality Labs: $50B+ cumulative losses; uncertain payback timeline
• TikTok competitive pressure for Gen-Z attention (demographic risk)

POSITION RATIONALE
Advertising duopoly (with Google) + AI infrastructure + AR hardware optionality.
Meta's 2022 "efficiency year" reset the cost base; margin expansion is durable.
7% allocation — smallest US-tech position due to regulatory risk premium.
""",
    },
]


def init_portfolio(db):
    existing = db.query(Position).first()
    if existing:
        return

    cash = INITIAL_CASH
    print("Initialising portfolio — fetching live prices...")

    for t in TRADES:
        price = get_current_price(t["symbol"])
        if not price:
            print(f"  SKIP {t['symbol']}: price unavailable")
            continue

        shares = (INITIAL_CASH * t["alloc"]) / price
        value = shares * price
        cash -= value

        trade = Trade(
            symbol=t["symbol"],
            company_name=t["company"],
            action="BUY",
            shares=round(shares, 6),
            price=round(price, 4),
            total_value=round(value, 2),
            timestamp=datetime.utcnow(),
            reasoning=t["reasoning"],
            market=t["market"],
            sector=t["sector"],
            portfolio_cash_after=round(cash, 2),
        )
        position = Position(
            symbol=t["symbol"],
            company_name=t["company"],
            shares=round(shares, 6),
            avg_cost=round(price, 4),
            market=t["market"],
            sector=t["sector"],
            investment_thesis=t["reasoning"],
        )
        db.add(trade)
        db.add(position)
        db.commit()
        send_trade_alert({
            "action": "BUY",
            "symbol": t["symbol"],
            "company": t["company"],
            "shares": round(shares, 6),
            "price": round(price, 4),
            "total_value": round(value, 2),
            "cash_after": round(cash, 2),
            "timestamp": datetime.utcnow().isoformat(),
            "reasoning": t["reasoning"],
        })
        print(f"  BUY {t['symbol']}: {shares:.4f} shares @ ${price:.2f} = ${value:.2f}")

    snap = PortfolioSnapshot(
        timestamp=datetime.utcnow(),
        total_value=INITIAL_CASH,
        cash=round(cash, 2),
        holdings_value=round(INITIAL_CASH - cash, 2),
    )
    db.add(snap)
    db.commit()
    print(f"Portfolio ready. Cash remaining: ${cash:.2f}")


def portfolio_state(db):
    positions = db.query(Position).all()
    holdings = []
    total_holdings = 0.0

    for p in positions:
        cur = get_current_price(p.symbol)
        prev = get_previous_close(p.symbol)
        if not cur:
            continue
        value = cur * p.shares
        cost = p.avg_cost * p.shares
        pnl = value - cost
        pnl_pct = (pnl / cost * 100) if cost else 0
        day_chg = ((cur - prev) / prev * 100) if prev else 0
        total_holdings += value
        holdings.append({
            "symbol": p.symbol,
            "company": p.company_name,
            "market": p.market,
            "sector": p.sector,
            "shares": round(p.shares, 6),
            "avg_cost": round(p.avg_cost, 4),
            "current_price": round(cur, 4),
            "current_value": round(value, 2),
            "cost_basis": round(cost, 2),
            "pnl": round(pnl, 2),
            "pnl_pct": round(pnl_pct, 2),
            "day_change_pct": round(day_chg, 2),
        })

    last_trade = db.query(Trade).order_by(Trade.id.desc()).first()
    cash = last_trade.portfolio_cash_after if last_trade else INITIAL_CASH
    total_val = total_holdings + cash
    total_cost = sum(h["cost_basis"] for h in holdings)
    total_pnl = total_holdings - total_cost

    return {
        "holdings": sorted(holdings, key=lambda x: x["current_value"], reverse=True),
        "cash": round(cash, 2),
        "total_holdings_value": round(total_holdings, 2),
        "total_portfolio_value": round(total_val, 2),
        "total_pnl": round(total_pnl, 2),
        "total_pnl_pct": round(total_pnl / total_cost * 100, 2) if total_cost else 0,
        "initial_capital": INITIAL_CASH,
        "num_positions": len(holdings),
    }


def execute_trade(db, symbol: str, action: str, alloc_pct: float,
                  company: str, market: str, sector: str, reasoning: str) -> dict | None:
    """Execute a live BUY or SELL trade, update positions, and send email alert."""
    price = get_current_price(symbol)
    if not price:
        print(f"[trade] Cannot get price for {symbol}")
        return None

    last = db.query(Trade).order_by(Trade.id.desc()).first()
    cash = last.portfolio_cash_after if last else INITIAL_CASH

    if action == "BUY":
        spend = cash * alloc_pct
        if spend > cash:
            print(f"[trade] Insufficient cash for {symbol}")
            return None
        shares = spend / price
        cash_after = cash - spend

        pos = db.query(Position).filter_by(symbol=symbol).first()
        if pos:
            total_shares = pos.shares + shares
            pos.avg_cost = round((pos.avg_cost * pos.shares + price * shares) / total_shares, 4)
            pos.shares = round(total_shares, 6)
        else:
            pos = Position(symbol=symbol, company_name=company, shares=round(shares, 6),
                           avg_cost=round(price, 4), market=market, sector=sector,
                           investment_thesis=reasoning)
            db.add(pos)

    elif action == "SELL":
        pos = db.query(Position).filter_by(symbol=symbol).first()
        if not pos:
            print(f"[trade] No position in {symbol} to sell")
            return None
        shares = pos.shares * alloc_pct
        proceeds = shares * price
        cash_after = cash + proceeds
        pos.shares = round(pos.shares - shares, 6)
        if pos.shares <= 0.0001:
            db.delete(pos)
    else:
        return None

    trade = Trade(
        symbol=symbol, company_name=company, action=action,
        shares=round(shares, 6), price=round(price, 4),
        total_value=round(shares * price, 2), timestamp=datetime.utcnow(),
        reasoning=reasoning, market=market, sector=sector,
        portfolio_cash_after=round(cash_after, 2),
    )
    db.add(trade)
    db.commit()

    trade_dict = {
        "action": action, "symbol": symbol, "company": company,
        "shares": round(shares, 6), "price": round(price, 4),
        "total_value": round(shares * price, 2), "cash_after": round(cash_after, 2),
        "timestamp": datetime.utcnow().isoformat(), "reasoning": reasoning,
    }
    send_trade_alert(trade_dict)
    print(f"[trade] {action} {symbol}: {shares:.4f} shares @ ${price:.2f}")
    return trade_dict
