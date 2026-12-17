---
name: landing-page-research
description: Research the live Google results for a landing page's target keywords, analyze the top-ranking pages, and write copy guidance into a Google Doc. Use when the user is writing landing page or service page copy, hands over a ClickUp ticket or keyword for a page, or asks what the top-ranking pages for a search are doing.
---

# Landing Page Research

Turn a page's target keywords into a copy brief grounded in what actually ranks today: who holds page 1, what those pages contain, where they are weak, and the outline that beats them. The deliverable is a Google Doc the copywriter works from.

## Inputs

- **ClickUp ticket** (usual case). Read it with `clickup_get_task` and `include: ["description"]`. It normally holds the goal, a keyword table with volumes and difficulty, suggested sections, pages to link to, keywords to skip, and which case study to use. Treat the ticket as the brief: its keywords, skips and case-study choice override your own picks.
- **No ticket**: ask for the target keyword and the site. Get volumes with DataForSEO `kw_data_google_ads_search_volume`, and difficulty with the method in `../seo-traffic-report/references/serp-adjusted-difficulty.md`.
- **Drive folder**: the user's link if given, otherwise the Articles folder `1465G94mhhMV1gEP04aaStZnUMjNTtAlh`. Confirm `canAddChildren` with `get_file_metadata` before writing.
- **Location / language**: United States / English unless the ticket says otherwise.

## Steps

1. **Pull the SERPs.** Call DataForSEO `serp_organic_live_advanced` (depth 10, `_save_result_to_file: true`) for the top 3 keywords by volume. With jq, extract per keyword: organic results (rank, domain, title, URL), People Also Ask questions, and the AI Overview text. Done when you have all three for every keyword.
2. **Classify the SERP.** Label each organic result as a vendor service page, a "top companies" listicle, or a guide/blog. Note which domains rank for several keywords (a sign one page can target them all) and how the AI Overview defines the category, since the intro should match that framing.
3. **Parse the competitors.** Run `on_page_content_parsing` (`_save_result_to_file: true`) on 6–8 ranking pages: every vendor page in the top 5 for the main keyword, the highest-ranking pages for the other keywords, and any small agency comparable to Idea Maker. Skip listicles. In code, get each page's word count (strip link URLs first) and its H1–H3 outline, then grep for prices, timelines, BAA/HIPAA/SOC 2/FHIR specifics, CTAs and proof (testimonials, case studies with numbers). Done when every parsed page has a row with words, structure, pricing, compliance depth, proof and CTA.
4. **Synthesize.** Find the sections that appear on nearly every ranking page (the table stakes), then the gaps: claims everyone makes but nobody proves, angles a lower-authority page wins with, and places where Idea Maker's strengths (development plus cloud/DevOps it runs after launch, AI workflow automation, HIPAA and fintech work) beat the field. Set a target word count from the comparable pages that rank.
5. **Write the doc.** Read the `anthropic-skills:google-workspace` skill and its `references/docs.md`, then build the doc from `references/brief-template.md` as HTML and create it with Drive `create_file` (`contentMimeType: "text/html"`, `parentId` = the folder). For long HTML, write it to a file and pass `textContent` as a `sha256:<hash>:<path>` reference.
6. **Verify.** Read the doc back with Drive `read_file_content` (`includeComments: true`) and check every heading and the competitor table landed. Then reply with the doc link and a short summary: what ranks, what winning pages share, and where to stand out.

## Rules for the brief

- **Case studies**: name only clients the ticket or user has cleared. Orasom is cleared for healthcare pages. SurgPass must never be named, suggested or described, even anonymously.
- **Claims Idea Maker can back.** Recommend only claims the user can prove. "HIPAA certified" does not exist as a certification; recommend SOC 2 or HITRUST only if the user says Idea Maker holds them.
- **Paraphrase competitors.** Describe what their pages do in your own words; quote a headline only when the exact phrasing is the point, under 15 words.
- **Data sources**: volumes from Google Ads via DataForSEO, difficulty from Ahrefs adjusted for the DR of ranking sites. Ahrefs traffic estimates stay out of the brief.
- **Later edits** (a removed client, a new case study) go into the same doc with the Google Docs `update_doc` connector, `replaceAllText` for wording swaps, and the same change goes into the ClickUp ticket's description so the two stay in sync.
