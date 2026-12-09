import requests
import json
import re
import time
import os
from bs4 import BeautifulSoup
from datetime import datetime, date
from pathlib import Path


class ArxivScraper:
    def __init__(self, base_url, filename, delay=1.0):
        # SET VARIABLES
        self.current_day = date.today().strftime("%Y_%m_%d")
        self.BASE_DIR = Path(__file__).parent

        self.base_url = base_url
        self.filename = f"{filename}_{self.current_day}.jsonl"
        self.delay = delay
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/115.0 Safari/537.36"
        }

    def scrape(self):
        all_results = []
        start = 0
        per_page = 50

        os.makedirs("./data-contamination-literature-review/results", exist_ok=True)

        while True:
            url = f"{self.base_url}&start={start}"
            print(f"Fetching results {start}-{start + per_page}...")

            response = requests.get(url, headers=self.headers)
            if response.status_code != 200:
                print("Failed to fetch the page:", response.status_code)
                break

            soup = BeautifulSoup(response.text, "html.parser")
            items = soup.find_all("li", class_="arxiv-result")
            if not items:
                print("No more results found.")
                break

            results = self.parse_results(items)
            all_results.extend(results)

            # Stop if fewer than per_page results are returned
            if len(items) < per_page:
                print("Last page reached.")
                break

            start += per_page
            time.sleep(self.delay)

        self.save_to_json(all_results)
        print(f"Exported {len(all_results)} results to {self.filename}")

        return all_results

    def parse_results(self, items):
        results = []
        for item in items:
            title_tag = item.find("p", class_="title is-5 mathjax")
            authors_tag = item.find("p", class_="authors")
            abstract_tag = item.find(
                "span", class_="abstract-full has-text-grey-dark mathjax"
            )
            categories_tag = item.find_all(
                "span", class_="tag is-small is-link tooltip is-tooltip-top"
            )
            categories = ", ".join([elem.text.strip() for elem in categories_tag])
            # Extract the date between the "Submitted" and "originally announced" spans
            date_section = item.find("p", class_="is-size-7")
            submitted_date = ""
            if date_section:
                html = str(date_section)
                match = re.search(
                    r'<span class="has-text-black-bis has-text-weight-semibold">originally announced</span>\s*([A-Za-z]+\s+\d{4})',
                    html,
                )

                if match:
                    submitted_date = match.group(1).strip()

            date_tag = submitted_date

            # Extract date in "DD Month, YYYY" and convert to "YYYY-MM-DD"
            def parse_date(date_str):
                months = {
                    "January": "01",
                    "February": "02",
                    "March": "03",
                    "April": "04",
                    "May": "05",
                    "June": "06",
                    "July": "07",
                    "August": "08",
                    "September": "09",
                    "October": "10",
                    "November": "11",
                    "December": "12",
                }
                date_str = date_str.strip().rstrip(".")

                # "16 March, 2026" -> "2026-03-16"
                m = re.match(r"(\d{1,2})\s+([A-Za-z]+),?\s+(\d{4})$", date_str)
                if m:
                    day, month, year = m.groups()
                    return f"{year}-{months.get(month, '01')}-{int(day):02d}"

                # "March 2026" -> "2026-03"
                m = re.match(r"([A-Za-z]+)\s+(\d{4})$", date_str)
                if m:
                    month, year = m.groups()
                    return f"{year}-{months.get(month, '01')}"

                return date_str

            date_tag = parse_date(submitted_date)
            title = title_tag.text.strip() if title_tag else ""
            authors = (
                authors_tag.text.replace("Authors:", "").replace("\n", "").strip()
                if authors_tag
                else ""
            )
            authors = re.sub(r"\s{2,}", " ", authors)
            abstract = abstract_tag.text.strip() if abstract_tag else ""

            if "stat" in categories or "math" in categories:
                continue

            if not categories.startswith("cs"):
                continue

            results.append(
                {
                    "title": title,
                    "authors": authors,
                    "abstract": abstract,
                    "categories": categories,
                    "online": date_tag,
                }
            )
        return results

    def save_to_json(self, results):
        OUT_DIR = self.BASE_DIR / "results" / datetime.now().strftime("%Y_%m_%d")
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        OUT_DIR = OUT_DIR / self.filename

        if results:
            with open(OUT_DIR, "w", encoding="utf-8") as f:
                json.dump(results, f, ensure_ascii=False, indent=2)
        else:
            print("No rows written...")


if __name__ == "__main__":
    base_url = "https://arxiv.org/search/advanced?advanced=&terms-0-operator=AND&terms-0-term=contamination+OR+leakage&terms-0-field=abstract&terms-1-operator=AND&terms-1-term=%22large+language+models%22+OR+LLMs&terms-1-field=abstract&terms-2-operator=AND&terms-2-term=data+OR+benchmark+OR+dataset&terms-2-field=abstract&terms-3-operator=NOT&terms-3-term=cs.CR&terms-3-field=all&classification-computer_science=y&classification-physics_archives=all&classification-include_cross_list=include&date-year=&date-filter_by=date_range&date-from_date=2023-01-01&date-to_date=2026-04-01&date-date_type=announced_date_first&abstracts=show&size=50&order="
    scraper = ArxivScraper(base_url, "arxiv_results")
    scraper.scrape()
