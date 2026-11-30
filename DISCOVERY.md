# SectorSetu discovery

**Checked 30 November 2026.** Python Playwright with Chromium opened the NITI for States homepage, all ten sector pages, the Best Practices landing page, the full listing, two Agriculture detail pages, and About Us. I inspected the browser's network responses and replayed a small sample of public catalog requests without signing in.

The live listing reported **8,150 Best Practices**. The ten named sectors had **7,799** records combined, including **1,063** in Agriculture & Allied Services. The other **351** were filed under **Multiple Sectors**. The listing and detail text are available as JSON, so the scraper can use Python's standard library for the catalog and leave Playwright as a discovery and verification tool. [Homepage](https://www.nitiforstates.gov.in/) · [Explore All Best Practices](https://www.nitiforstates.gov.in/best-practice-explore)

## Sectors and counts

The labels below match the live sector pages and catalog filters. The counts are a snapshot. Each number matched both the catalog's grouped count and the filtered listing's response total. Each sector page opened with HTTP 200 in Playwright.

| Exact sector name and sector page | Best Practices listing | Records |
| --- | --- | ---: |
| [Agriculture & Allied Services](https://www.nitiforstates.gov.in/sector?sector=Agriculture%20%26%20Allied%20Services) | [Agriculture & Allied Services results](https://www.nitiforstates.gov.in/best-practice-explore#?sector=Agriculture%20%26%20Allied%20Services) | 1,063 |
| [Education](https://www.nitiforstates.gov.in/sector?sector=Education) | [Education results](https://www.nitiforstates.gov.in/best-practice-explore#?sector=Education) | 1,001 |
| [Energy](https://www.nitiforstates.gov.in/sector?sector=Energy) | [Energy results](https://www.nitiforstates.gov.in/best-practice-explore#?sector=Energy) | 524 |
| [Health & Nutrition](https://www.nitiforstates.gov.in/sector?sector=Health%20%26%20Nutrition) | [Health & Nutrition results](https://www.nitiforstates.gov.in/best-practice-explore#?sector=Health%20%26%20Nutrition) | 1,512 |
| [Skilling Livelihoods & Labour Welfare](https://www.nitiforstates.gov.in/sector?sector=Skilling%20Livelihoods%20%26%20Labour%20Welfare) | [Skilling Livelihoods & Labour Welfare results](https://www.nitiforstates.gov.in/best-practice-explore#?sector=Skilling%20Livelihoods%20%26%20Labour%20Welfare) | 777 |
| [Manufacturing](https://www.nitiforstates.gov.in/sector?sector=Manufacturing) | [Manufacturing results](https://www.nitiforstates.gov.in/best-practice-explore#?sector=Manufacturing) | 166 |
| [MSME](https://www.nitiforstates.gov.in/sector?sector=MSME) | [MSME results](https://www.nitiforstates.gov.in/best-practice-explore#?sector=MSME) | 303 |
| [Tourism](https://www.nitiforstates.gov.in/sector?sector=Tourism) | [Tourism results](https://www.nitiforstates.gov.in/best-practice-explore#?sector=Tourism) | 659 |
| [Urbanization](https://www.nitiforstates.gov.in/sector?sector=Urbanization) | [Urbanization results](https://www.nitiforstates.gov.in/best-practice-explore#?sector=Urbanization) | 739 |
| [Water & WASH](https://www.nitiforstates.gov.in/sector?sector=Water%20%26%20WASH) | [Water & WASH results](https://www.nitiforstates.gov.in/best-practice-explore#?sector=Water%20%26%20WASH) | 1,055 |
| Multiple Sectors (catalog category) | [Multiple Sectors results](https://www.nitiforstates.gov.in/best-practice-explore#?sector=Multiple%20Sectors) | 351 |

The sector pages show a selection of practices. For example, the Agriculture page requested ten via `bestpractices_usecases?_sort=-sequence_no&_limit=10&sector=...`. The full listing is the source for complete coverage. The Multiple Sectors listing link also worked in Playwright. Its sampled rows had `sector: "Multiple Sectors"` and `sub_sector: "Multiple Subsectors"`. The proposed scope is to collect those 351 under their source label as well, keeping the ten named sector cards and every sector's official result count intact. [Best Practices landing page](https://www.nitiforstates.gov.in/best-practice-landing) · [Grouped sector counts](https://www.nitiforstates.gov.in/bestpractices_usecases?_by=sector&_c=id%7Ccount)

## Cross-cutting themes

| Exact filter label | Catalog records |
| --- | ---: |
| Gender & Social Inclusion | 3,173 |
| Climate | 2,164 |

The live filter also lists **Digital Technology**, **Innovation**, **Monitoring & Evaluation**, and **SDG**. Preserve all source tags in the data so the two requested filters can use the exact labels above. A record may have several tags, so these theme counts overlap. For example, a sampled Agriculture record had both Gender & Social Inclusion and Climate. [Explore All Best Practices](https://www.nitiforstates.gov.in/best-practice-explore) · [Theme metadata](https://www.nitiforstates.gov.in/bestpractices_usecases?_by=horizontal_1)

## Listing and pagination

The HTML response contains the page structure and JavaScript templates. The rendered listing fills those templates from a read-only JSON search. The UI has numbered page buttons and previous and next arrows. It requests 16 records at a time. The browser keeps filters and the current page in the URL fragment after `#?`. [Listing](https://www.nitiforstates.gov.in/best-practice-explore) · [Listing JavaScript](https://www.nitiforstates.gov.in/js/best_practices_explore.js)

The browser sends `POST https://www.nitiforstates.gov.in/search_resources` with one form field named `data`, encoded as `application/x-www-form-urlencoded`. Its value is a JSON string. Clicking page 2 in the Agriculture listing sent the request below and displayed records 17 to 32 of 1,063.

```json
{
  "index": "best_practices",
  "query": "",
  "page_size": 16,
  "offset": 16,
  "filter": {"sector": ["Agriculture & Allied Services"]}
}
```

The response includes `total`, `offset`, `page_size`, and the rows at `result.best_practices`. Send `filter: {}` for the whole catalog, or `"horizontals": ["Climate"]` inside the filter for the Climate tag. The listing uses `offset = (page - 1) * page_size`. Direct Agriculture requests returned 16 distinct rows at each of offsets 0 and 16 with zero overlap, seven rows at offset 1,056, and an empty page at offset 1,072. A separate test with `page_size: 32` returned 32 rows and the same sector total. The scraper can advance by the returned page size, finish when it reaches the reported total, and flag an empty intermediate page or a unique record count below the total. [Listing JavaScript](https://www.nitiforstates.gov.in/js/best_practices_explore.js)

## Detail pages and available fields

Every listing row links to `/best-practice-detail?id=<id>`. Playwright observed the site check `GET /bestpractices_detailedcases?id=<id>`, then choose one of two JSON detail routes.

| Example | JSON route used by the page | Content observed |
| --- | --- | --- |
| [Standard practice, ID 103830](https://www.nitiforstates.gov.in/best-practice-detail?id=103830) | [`bestpractices_usecases_all?id=103830`](https://www.nitiforstates.gov.in/bestpractices_usecases_all?id=103830) | The detail page's 539-character `brief_description` matched the listing's `description` exactly. The detail response adds source information. |
| [Detailed case study, ID 102734](https://www.nitiforstates.gov.in/best-practice-detail?id=102734) | [`best_practices_detail_data?id=102734`](https://www.nitiforstates.gov.in/best_practices_detail_data?id=102734) | The same 530-character brief appeared in the listing, and the detail JSON supplied additional sections. |

The listing marks the two examples `detailed: "n"` and `detailed: "y"`, respectively. The standard detail view and detailed case table accepted repeated `id` parameters. The case study renderer’s `best_practices_detail_data` route returned only the first rich record in a larger batch, while `bestpractices_detailedcases` returned the source description sections for the requested IDs. Some case rows failed JSON serialization. The public CSV format on the same endpoint returned those original fields, including text represented as byte strings in UTF-8 and Windows-1252. Use the listed record IDs to verify that responses correspond to the visible catalog. The site also sends analytics and visitor-interaction requests during normal browsing. The scraper needs only the catalog reads. [Detail JavaScript](https://www.nitiforstates.gov.in/js/best_practices_detail.js)

| Output field | Source and proposed handling |
| --- | --- |
| `id` | Listing `id`. Use it in the official detail URL. |
| `title` | Listing or detail `name`, kept verbatim. |
| `sector` | Exact catalog `sector` label. |
| `themes` | `horizontal_1`, `horizontal_2`, `horizontal_3`, and the combined listing value `horizontals`. Keep source spelling, deduplicate tags, and use an empty list when untagged. |
| `state_or_ut` | `state` when present. The catalog can also provide `district`, `block`, `country`, `continent`, and `geography`. Use a null state when the source omits it, including for international records. |
| `summary` | Source `description` in the listing or `brief_description` in details. Use the available text verbatim. |
| `full_description` | The complete text the portal provides. Detailed cases can include `background_context`, `problem_statement`, `best_practices`, `project_outcomes`, `key_takeaways`, `implementation`, `project_duration`, `funding_arrangements`, and `award`. Retain the original text and source section order. For a standard record with only a brief, that brief is the entire portal description. Some records link out to documents or multimedia for more. |
| `year` | No universal year field. The detailed example had `yop: "2020"`; both example records had a null listing `date` and null detail `date_of_completion`. Use an explicitly sourced year where available and leave it null otherwise. |
| `source_url` | Official NITI for States detail URL and deduplication key. Details can also supply publication credits and external links via `source`, `links`, `s3_link`, and `s3_links`. These are distinct from the detail URL. |
| `scraped_at` | Timestamp generated by the scraper in UTC. This supplies the website's Last updated date. |

## Robots, terms, and attribution

- Both official `/robots.txt` URLs returned **HTTP 404** with the site's error page. There was no published robots directive at those URLs on the check date. Recheck before a full run and use the requested 1–2 second spacing, clear user agent, serial requests, and backoff. [Bare domain robots.txt](https://nitiforstates.gov.in/robots.txt) · [www robots.txt](https://www.nitiforstates.gov.in/robots.txt)
- The current visible Legal Disclaimer reserves rights to NITI Aayog. The Content Disclaimer says the portal draws material from ministry, state government, and multilateral sources, and explains limits around accessibility and translations. I found no separate terms or current republication grant in the homepage, listing, or About Us navigation and footer. [Homepage footer](https://www.nitiforstates.gov.in/) · [About Us](https://www.nitiforstates.gov.in/about-us)
- The older wording referenced in the brief remains in a commented-out part of the homepage HTML and appears in an older portal document. It required unaltered reproduction, acknowledgment, and the accompanying disclaimer. The current visible footer uses different wording. The main NITI Aayog website has a separate copyright policy that requires permission for material on that portal and directs readers to the rights holder for third-party material. Its scope does not establish a reuse grant for NITI for States. [Older portal footer](https://www.nitiforstates.gov.in/public-assets/images/annamayya.pdf) · [NITI Aayog copyright policy](https://www.niti.gov.in/copyright-policy)
- The scope of permission to republish all record text on a public GitHub repository and Vercel site remains unverified. The portal lists `nfs-niti@gov.in` as its contact. The intended attribution remains the requested visible source and unofficial-status statement, the applicable disclaimer, and an official detail link on every card. [NITI for States contact and disclaimer](https://www.nitiforstates.gov.in/)

Phase 1 ends with this report. The catalog totals are verified snapshots from the live site. A full download and per-record audit belong to Phase 2.
