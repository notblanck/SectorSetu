# SectorSetu

SectorSetu is a static finder for best practices from NITI for States. Choose one or more of the ten official sectors, then search their records, filter by state or union territory, and filter by Climate or Gender & Social Inclusion. The picker also offers the portal's Multiple Sectors category. Each card links to its original NITI for States page.

If you are starting from GitHub, install [Git](https://git-scm.com/downloads) and run these commands from the folder where you want the project:

```text
git clone https://github.com/notblanck/SectorSetu.git
cd SectorSetu
```

## Run on Windows

Install [Python 3.10 or later](https://www.python.org/downloads/). Open a terminal in the `SectorSetu` project folder, which contains this README. The scraper uses Python's standard library and requires no environment variables or extra packages.

### Command Prompt

```bat
py -3 --version
py -3 scraper\scrape.py
py -3 scraper\check_data.py
start "" site\index.html
```

### PowerShell

```powershell
py -3 --version
py -3 scraper/scrape.py
py -3 scraper/check_data.py
Start-Process .\site\index.html
```

## Run on macOS or Linux

From the `SectorSetu` project folder, run the following commands. Open `site/index.html` from your file manager after the checks pass.

```bash
python3 --version
python3 scraper/scrape.py
python3 scraper/check_data.py
```

If you prefer an HTTP preview, run `python3 -m http.server 8000 --bind 127.0.0.1` from the project folder and open [the local site](http://127.0.0.1:8000/site/). Use `py -3` in place of `python3` on Windows. Press Ctrl+C in the terminal to stop the preview.

## Scrape a single sector or update the catalog

Use the following commands from the project folder. Replace `python3` with `py -3` on Windows.

```bash
python3 scraper/scrape.py --sector agriculture
python3 scraper/check_data.py --sector agriculture
```

A full run can take several minutes because requests are spaced at least 1.5 seconds apart. Rerun the same command after an interruption to continue from the last saved page. Completed sectors are reused unless you request a refresh. To update the full catalog from the source, run:

```bash
python3 scraper/scrape.py --refresh
python3 scraper/check_data.py
```

You can combine `--refresh` with `--sector agriculture` to update just Agriculture. Run `python3 scraper/scrape.py --help` to see the other sector names accepted by the command. To see ongoing progress or diagnose errors, open `data/scrape.log`.

The scraper compares the number of unique records per sector with the source's reported total. It uses the original CSV fields when the source cannot return a case study as JSON. If the total changes mid-run or a page repeats records, it reports the issue and starts that sector again on the next run. When the site fails to return a detailed case study, SectorSetu keeps the available original text and records the missing detail by ID in the log. Dates and states are shown when available in the retrieved fields. A record can link to a source PDF or video for additional material.

## Run the scraper tests

From the project folder, run `py -3 -m unittest discover -s scraper` on Windows or `python3 -m unittest discover -s scraper` on macOS and Linux. These tests check the source's text encodings without connecting to NITI for States.

## Playwright setup for browser verification

Playwright was used to discover the site's JSON requests and to verify the browser experience. The ongoing scraper calls those endpoints directly. To install the optional browser tools, run the commands for your OS from the project folder.

**Windows CMD and PowerShell**

```bat
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m playwright install chromium
```

**macOS and Linux**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m playwright install chromium
```

On supported Linux distributions, `.venv/bin/python -m playwright install --with-deps chromium` also installs Chromium's operating-system dependencies. [Playwright installation guide](https://playwright.dev/python/docs/intro)

## Deploy the static site

Generate the deployable folder after the scrape. The default package publishes the searchable index with official detail links. The repository ships a public snapshot in `data/public-index.json`. A local full-text copy remains available in `site/index.html`. Use `--include-text` only when you have permission to republish the source text.

```bash
python3 scraper/package_site.py
```

Use `py -3 scraper/package_site.py` on Windows. The command writes `dist/index.html`, its assets, and `dist/data/initiatives.json`. It is safe to rebuild `dist/` when the catalog changes.

- **Vercel** · Import the repository into Vercel to build the checked-in public index. Keep the project root at the repository root. To deploy a fresh local package with Node.js installed, run `npx vercel@latest deploy dist --prod` from the project folder. Sign in if prompted, select your Vercel team, and choose a project. Use the **Other** framework preset for this static site and leave build commands empty. [Vercel deploy command](https://vercel.com/docs/cli/deploy)
- **Netlify** · Sign in and upload the entire `dist` folder through Netlify Drop. [Netlify Drop](https://app.netlify.com/drop)
- **GitHub Pages** · Use a publishing branch such as `gh-pages` and upload the contents of `dist/` to that branch with `index.html` at its root. Keep the `data` folder alongside it. In the repository settings, open **Pages**, choose **Deploy from a branch**, and select `gh-pages` and `/ (root)`. [GitHub Pages publishing source](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)

## Project files

| Location | Purpose |
| --- | --- |
| `scraper/scrape.py` | Downloads public listing pages and details, saves progress, and exports the catalog. |
| `scraper/check_data.py` | Prints counts and flags empty sectors, duplicate links, and invalid records. |
| `scraper/package_site.py` | Copies the site and catalog to a host-ready folder. |
| `data/initiatives.json` | Generated full-text catalog for local use. |
| `data/public-index.json` | Published snapshot containing record titles, factual tags, and official links. |
| `data/checkpoint.sqlite3` | Generated checkpoint database. Keep it to resume an interrupted run. |
| `data/scrape.log` | Generated progress and error log. |
| `site/index.html`, `site/styles.css`, `site/app.js` | The static website. |
| `site/local-catalog.js` | Generated data copy for opening the local HTML file directly. |
| `DISCOVERY.md` | Live site findings, counts, source names, endpoints, and disclaimer notes. |

The generated local catalog, checkpoint, log, and deploy folder are excluded from Git. Source title and description text is displayed verbatim. Local previews show the data as of the **Last updated** date in the footer.

Source: NITI for States, NITI Aayog, Government of India (nitiforstates.gov.in). Content reproduced unaltered. This is an unofficial project, not affiliated with NITI Aayog. [Original Legal and Content Disclaimers](https://www.nitiforstates.gov.in/#footer-sub-update)
