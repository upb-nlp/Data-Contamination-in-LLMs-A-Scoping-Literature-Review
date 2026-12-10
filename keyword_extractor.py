from keybert import KeyBERT
import html
import json
import re
from pathlib import Path
from wordcloud import WordCloud
import matplotlib.pyplot as plt
import sys

sys.stdout.reconfigure(encoding="utf-8")


class KeywordExtractor:
    TITLE_REPLACEMENTS: dict[str, str] = {
        "Addressing Data Leakage in HumanEval Using Combinatorial Test Design": "Addressing Data Leakage in HumanEval using Combinatorial Test Design",
        "An Open-Source Data Contamination Report for Large Language Models": "An Open Source Data Contamination Report for Large Language Models",
        "ConDefects: A Complementary Dataset to Address the Data Leakage Concern for LLM-Based Fault Localization and Program Repair": "ConDefects: A New Dataset to Address the Data Leakage Concern for LLM-based Fault Localization and Program Repair",
        "DyCodeEval: Dynamic Benchmarking of Reasoning Capabilities in Code Large Language Models Under Data Contamination": "Dynamic Benchmarking of Reasoning Capabilities in Code Large Language Models Under Data Contamination",
        "CODEMORPH: Mitigating Data Leakage in Large Language Model Assessment": "CodeMorph: Mitigating Data Leakage in Large Language Model Assessment",
        "MEGAVERSE : Benchmarking Large Language Models Across Languages, Modalities, Models and Tasks": "MEGAVERSE: Benchmarking Large Language Models Across Languages, Modalities, Models and Tasks",
        "SciEval: A Multi -Level Large Language Model Evaluation Benchmark for Scientific Research": "SciEval: A Multi-Level Large Language Model Evaluation Benchmark for Scientific Research",
        "Quantifying and Analyzing Entity -Level Memorization in Large Language Models": "Quantifying and Analyzing Entity-level Memorization in Large Language Models",
        "Towards Multiple References Era - Addressing Data Leakage and Limited Reference Diversity in Machine Translation Evaluation": "Towards Multiple References Era -- Addressing Data Leakage and Limited Reference Diversity in NLG Evaluation",
    }
    paid_articles: list[str] = [
        "Detecting Data Contamination in Code Generation Benchmarks via DiffMIA",
        "BenchGuard: A Two-Layer Framework for Contamination-Aware Evaluation of LLM Vulnerability Detection",
        "DataDecon: Data Cleansing Tools for Large Language Model with Efficient Decontamination Techniques",
    ]
    final_list_of_exclusions: list[str] = [
        "Quantifying construct validity in large language model evaluations"
    ]
    TOP_TRIGRAMS: int = 30

    def __init__(self, results_files: list, curated_file: str = "curated_papers.txt"):
        self.BASE_DIR: Path = Path(__file__).parent

        self.FULL_KEEP_LIST_TITLES = sorted(
            self.read_curated_titles(
                self.BASE_DIR / "results" / "2026_05_15" / curated_file
            )
        )
        print(f"CURATED TITLES: {len(self.FULL_KEEP_LIST_TITLES)}")

        abstracts_by_key = {}
        for file_path in results_files:
            for item in self.read_jsonl_file(self.BASE_DIR / file_path):
                key = self.normalize_title(item.get("title") or "")
                abstract = (item.get("abstract") or "").strip()
                if key and abstract:
                    abstracts_by_key.setdefault(key, abstract)

        replacements = {
            self.normalize_title(old): self.normalize_title(new)
            for old, new in self.TITLE_REPLACEMENTS.items()
        }

        self.abstracts_dict = {}
        missing_titles = []
        for title in self.FULL_KEEP_LIST_TITLES:
            key = self.normalize_title(title)
            abstract = abstracts_by_key.get(key) or abstracts_by_key.get(
                replacements.get(key)
            )
            if abstract:
                self.abstracts_dict[title] = abstract
            else:
                missing_titles.append(title)

        print(f"Total abstracts found: {len(self.abstracts_dict)}")

        if len(missing_titles):
            print(f"Missing titles: {len(missing_titles)}")

            for title in missing_titles:
                print(f"MISSING: {title}")

        self.kw_model = KeyBERT()
        self.keybert_trigrams_list = []

    def normalize_title(self, title: str) -> str:
        title = re.sub(r"</?[a-zA-Z]+>", "", html.unescape(title))
        return "".join(char for char in title.casefold() if char.isalnum())

    def read_curated_titles(self, filepath: Path) -> list[str]:
        if not filepath.exists():
            raise FileNotFoundError(f"Curated papers file not found: {filepath}")

        if filepath.suffix.lower() in {".json", ".jsonl"}:
            titles = [
                item if isinstance(item, str) else item.get("title") or ""
                for item in self.read_jsonl_file(filepath)
            ]
        else:
            titles = filepath.read_text(encoding="utf-8-sig").splitlines()

        return [title.strip() for title in titles if title.strip()]

    def read_jsonl_file(self, filepath: Path) -> list:
        if not filepath.exists():
            print(f"Warning: File not found: {filepath}")
            return []

        content = filepath.read_text(encoding="utf-8-sig").strip()

        if not content:
            return []

        try:
            data = json.loads(content)
            return data if isinstance(data, list) else [data]
        except json.JSONDecodeError:
            pass

        data = []

        for line_number, line in enumerate(content.split("\n"), start=1):
            line = line.strip()
            if not line:
                continue

            try:
                data.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON in {filepath}, line {line_number}: {exc}"
                ) from exc

        return data

    def extract_trigrams(self):
        best_scores = {}

        for abstract in self.abstracts_dict.values():
            keywords = self.kw_model.extract_keywords(
                abstract, keyphrase_ngram_range=(3, 3), top_n=1
            )
            for phrase, score in keywords:
                best_scores[phrase] = max(score, best_scores.get(phrase, score))

        self.keybert_trigrams_list = sorted(
            best_scores.items(), key=lambda x: x[1], reverse=True
        )[: self.TOP_TRIGRAMS]
        print(
            f"Total papers processed for keyword extraction: {len(self.abstracts_dict)}"
        )

    def generate_wordcloud(
        self, keywords: list, filename: str = "keybert_trigrams.png"
    ):
        if not keywords:
            print("No keywords to plot")
            return

        wc = WordCloud(
            width=700, height=600, background_color="white", collocations=False
        )
        wc.generate_from_frequencies(dict(keywords))

        plt.figure(figsize=(10, 5))
        plt.imshow(wc, interpolation="bilinear")
        plt.axis("off")
        plt.savefig(
            Path(self.BASE_DIR / "figures" / filename), dpi=300, bbox_inches="tight"
        )
        print(f"Saved to {self.BASE_DIR / 'figures' / filename}")
        plt.show()


if __name__ == "__main__":
    extractor = KeywordExtractor(
        [
            "results/2026_05_15/arxiv_results_2026_05_15.jsonl",
            "results/2026_05_15/abstract.jsonl",
        ],
        curated_file="curated_papers.txt",
    )
    extractor.extract_trigrams()
    extractor.generate_wordcloud(extractor.keybert_trigrams_list)
