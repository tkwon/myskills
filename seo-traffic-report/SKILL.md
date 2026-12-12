---
name: seo-traffic-report
description: Build an SEO traffic report for a site from the connected GA4, Search Console, Microsoft Clarity, DataForSEO and Ahrefs tools, with keyword difficulty adjusted for the authority of the sites actually ranking. Use when the user asks for a traffic report, SEO report, monthly/weekly SEO review, keyword opportunities, or "how is <site> doing in search".
---

# SEO Traffic Report

Pull one site's data from five connected sources, combine it, and deliver a single report with keyword opportunities scored by **SERP-adjusted difficulty**.

## Data source rules (do not deviate)

| Need | Use | Never use |
|---|---|---|
| Real traffic, conversions, landing pages | GA4 (`run_report`) | Ahrefs or DataForSEO estimates |
| Real Google clicks, impressions, CTR, position | Search Console (`search_analytics`) | — |
| Keyword search volume | Google Ads volume via DataForSEO (`kw_data_google_ads_search_volume`). For queries the site already gets impressions for, show GSC impressions next to it as ground truth | Ahrefs volume |
| Traffic estimates for the site and competitors | DataForSEO (`dataforseo_labs_bulk_traffic_estimation`, `dataforseo_labs_google_domain_rank_overview`) | **Ahrefs traffic: the SEO lead considers it unreliable. Never show it.** |
| Keyword difficulty (KD), Domain Rating (DR), SERP authority | Ahrefs (`keywords-explorer-overview`, `serp-overview`, `site-explorer-domain-rating`) | — |
| Keyword gaps, competitor keywords | DataForSEO (`dataforseo_labs_google_domain_intersection`, `dataforseo_labs_google_ranked_keywords`, `dataforseo_labs_google_competitors_domain`) | — |
| On-page behavior, AI crawlers and citations | Microsoft Clarity (`query-analytics-dashboard`, `get-bot-activity-overview`, `get-citation-overview`) | — |

Tool names may have a connector prefix (e.g. `mcp__Dataforseo_api__...`). Load each tool's schema before calling it. If a source isn't connected or errors twice, skip that section, say so in the report, and keep going.

## Inputs

Ask only for what you can't find yourself. List the GA4 properties, GSC sites and Clarity projects and match them to the domain.
- Domain (required)
- GA4 property, GSC property, Clarity project. More than one Clarity connector may exist (one per business), so pick the one whose project matches the domain
- Competitors: up to 5. If none are given, take the top 5 from `dataforseo_labs_google_competitors_domain` and say they were auto-picked
- Location and language: default United States / English
- Period: default the last 28 days vs the previous 28 days, plus year over year when GA4 has the history

If the run is scheduled or unattended, use the defaults and note them at the top of the report.

## Steps

1. **GA4**: sessions, users, engaged sessions, key events and conversion rate, by default channel group. Then organic-search landing pages (top 25) with sessions, engagement rate and key events. Pull both periods.
2. **Search Console**: totals for both periods. Then queries and pages (up to 5,000 rows each) with clicks, impressions, CTR and position. Work out:
   - Winners and losers: largest click change by query and by page
   - Striking distance: queries at average position 4–20 with impressions ≥ 50
   - The site's own CTR by position (positions 1–10, rounded). Use it for traffic potential. Fall back to a standard CTR curve only when a position has under 500 impressions.
3. **Clarity**: for the top organic landing pages, pull dead clicks, rage clicks, quickbacks, excessive scrolling, scroll depth and JS errors. The Clarity dashboard only covers about the last 1–3 days, so label it as a recent snapshot, not period data. Add AI-crawler activity and AI citations if those tools return data.
4. **DataForSEO visibility**: estimated organic traffic and keyword count for the site and each competitor (`bulk_traffic_estimation` or `domain_rank_overview`). Then keyword gaps: keywords where at least 2 competitors rank top 20 and the site doesn't rank top 50.
5. **Build the keyword candidate list**: striking-distance queries (step 2) plus gap keywords (step 4), deduplicated, up to 100. Drop branded terms for the site and its competitors.
6. **Volume**: Google Ads search volume, CPC and competition for every candidate through `kw_data_google_ads_search_volume` (batch, one call per 1,000 keywords). Where GSC has impressions for the query, show them beside the volume.
7. **Difficulty**: score every candidate with the method in `references/serp-adjusted-difficulty.md`. Read that file before this step.
8. **Build and deliver** the report (see Output).

## Output

Do the arithmetic in code (pandas) on the saved tool results, not in your head. Deliver as a dashboard artifact if that type is available, otherwise as one self-contained HTML page. Sections:

1. **Headline**: one sentence on the period, plus KPI tiles (GA4 sessions, organic sessions, key events, GSC clicks, impressions, average position) with period-over-period change.
2. **Traffic**: sessions by channel over time, and the organic landing-page table (GA4 sessions joined to GSC clicks and position by URL).
3. **Search performance**: query and page winners and losers, plus the striking-distance table.
4. **On-page behavior** (Clarity snapshot): friction table for the top landing pages, plus AI crawler and citation notes.
5. **Competitive visibility**: DataForSEO estimated traffic and keywords, site vs competitors, labelled as estimates.
6. **Keyword opportunities**: top 25 by opportunity, with columns for keyword, Google volume, GSC impressions, current position, Ahrefs KD, median top-10 DR, site DR, footholds, adjusted KD, bucket, flag and opportunity. Add a separate short list of "Easy on paper" traps.
7. **Actions**: 5–8 specific actions tied to rows above (page, keyword, fix), ordered by expected impact.
8. **Methodology note**: data sources per section, date ranges, difficulty formula and weights, and any skipped sources.

Label every number with its source (GA4, GSC, DataForSEO est., Ahrefs, Clarity). Never put an Ahrefs traffic figure anywhere in the report.
