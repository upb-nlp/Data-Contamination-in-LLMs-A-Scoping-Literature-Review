import requests
import json
import time
from datetime import date, datetime
from pathlib import Path


class WebOfScienceFetcher:
    API_KEY: str = "YOUR_API_KEY_HERE"  # Replace with your actual API key
    LIMIT: int = 30
    SORT_FIELD: str = "TC+D"  # "RS+D"
    START_PAGE: int = 1

    def __init__(
        self,
        filename,
    ):
        # SET VARIABLES
        self.current_day = date.today().strftime("%Y_%m_%d")
        self.BASE_DIR = Path(__file__).parent

        self.url = "https://api.clarivate.com/apis/wos-starter/v2/documents"
        self.filename = f"{filename}_{self.current_day}.jsonl"
        self.headers = {"X-ApiKey": self.API_KEY, "Content-Type": "application/json"}
        self.params = {
            "db": "WOS",
            "q": 'TS=(contamination OR leakage) AND TS=("large language models" OR LLMs) AND TS=(data OR benchmark OR dataset) AND WC=("Computer Science") AND DOP=(2023-01-01/2026-04-01) AND DT=("article" OR "proceedings paper")',
            "limit": self.LIMIT,
            "page": self.START_PAGE,
            "sortField": self.SORT_FIELD,
        }
        self.all_results = []

    def fetch(self):
        while True:
            print(f"Fetching page {self.params['page']}...")

            response = requests.get(self.url, headers=self.headers, params=self.params)
            if response.status_code != 200:
                print(
                    f"Failed to retrieve data on page {self.params['page']}: {response.status_code}"
                )
                break

            data = response.json()
            documents = data.get("hits", [])
            if not documents:
                break

            self.all_results.extend(documents)
            total_records = data.get("metadata", {}).get("total", 0)
            if self.params["page"] * self.params["limit"] >= total_records:
                break
            self.params["page"] += 1
            time.sleep(1)

    def save(self):
        OUT_DIR = self.BASE_DIR / "results" / datetime.now().strftime("%Y_%m_%d")
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        OUT_DIR = OUT_DIR / self.filename

        if self.all_results:
            with open(
                OUT_DIR,
                "w",
                encoding="utf-8",
            ) as f:
                json.dump(self.all_results, f, ensure_ascii=False, indent=4)
            print(
                f"Retrieved {len(self.all_results)} documents and saved to {self.filename}"
            )
        else:
            print("No rows written...")


if __name__ == "__main__":
    fetcher = WebOfScienceFetcher(filename="web_of_science_results")
    fetcher.fetch()
    fetcher.save()
