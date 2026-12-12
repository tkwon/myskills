# SERP-adjusted difficulty

Ahrefs KD measures the backlinks of the top 10 pages. A keyword can show as "easy" when the top 10 are pages with few links on very high-authority domains (Forbes, Healthline, Reddit, big brands). This method scales KD by who actually ranks, relative to this site.

## Per keyword

1. `KD` = Ahrefs KD (0–100) from `keywords-explorer-overview` (batch keywords where the tool allows).
2. Get the top 10 organic results with each result's DR from Ahrefs `serp-overview`. Skip SERP features: ads, People Also Ask, video and image packs. If a result has no DR, get it from DataForSEO `backlinks_bulk_ranks` with `rank_scale` set to the 0–100 scale (or divide a 0–1000 rank by 10). Mark those values as converted.
3. `site_DR` = Ahrefs `site-explorer-domain-rating` for the domain (fetch once).
4. Compute:
   - `median_DR` = median DR of the top 10
   - `gap` = `median_DR − site_DR`
   - `authority_score` = clamp(50 + 1.25 × gap, 0, 100)
   - `footholds` = number of top-10 results with DR ≤ `site_DR + 5` (proof a site this size can rank)
   - `adjusted_KD` = clamp(round(0.4 × KD + 0.6 × authority_score − 8 × min(footholds, 2)), 0, 100)
5. Bucket: 0–29 **Easy**, 30–49 **Medium**, 50–69 **Hard**, 70+ **Very hard**.
6. Flags:
   - **"Easy on paper"**: KD < 20 and adjusted_KD ≥ 50. List the high-DR domains holding the top spots.
   - **"Hidden opportunity"**: KD ≥ 40 but footholds ≥ 2.

## Weights

The weights (0.4 / 0.6, 1.25, 8, +5) are starting values for the SEO lead to tune. Show them in the report's methodology note. If the user gives new weights, use those for the run.

## Worked example

KD 5, site DR 20, top-10 median DR 85 → gap 65 → authority 100 → adjusted 0.4×5 + 0.6×100 = 62 → **Hard**, flagged "Easy on paper".

## Opportunity score

Use this to rank candidates:
- `traffic_potential` = Google Ads volume × the site's CTR at target position 3 (or position 1 if already top 3)
- `opportunity` = traffic_potential × (100 − adjusted_KD) / 100

Sort by opportunity.
