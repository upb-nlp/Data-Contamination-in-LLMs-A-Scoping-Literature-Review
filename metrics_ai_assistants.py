from pathlib import Path
import json
import re
import unicodedata
import pdfplumber


class TextReader:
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

    def __init__(self):
        self.BASE_DIR: Path = Path(__file__).parent

        curated_titles = [
            self.process_line(title)
            for title in self.read_text_file(
                self.BASE_DIR / "results" / "2026_05_15" / "curated_papers.txt"
            )
        ]

        # Filter out paid articles
        self.FULL_KEEP_LIST_TITLES = sorted(
            set(
                self.TITLE_REPLACEMENTS.get(title, title)
                for title in curated_titles
                if title
                and title not in self.paid_articles
                and title not in self.final_list_of_exclusions
            )
        )

        print(f"{len(self.FULL_KEEP_LIST_TITLES)} unique titles in the keep list")

    def process_line(self, line: str) -> str:
        # Remove HTML tags and strip whitespace
        line = line.replace("</i>", "").replace("<i>", "")
        return line.strip()

    def read_text_file(self, filepath: str):
        # Reads lines from a text file, lowercasing and stripping whitespace
        data = []
        with open(filepath, encoding="utf-8") as f:
            for line in f:
                data.append(line.strip())
        return data

    def read_json_file(self, filepath) -> list[str]:
        # Reads and extracts titles from a JSON file
        with open(filepath, encoding="utf-8") as f:
            data = json.load(f)

        papers = data["papers"] if isinstance(data, dict) else data

        titles = []
        for p in papers:
            title = (p.get("title") or "").strip()
            if title:  # skip entries with no title
                titles.append(title)
        return titles

    def read_pdf_file(self, filepath: str):
        # Extracts titles from tables within a PDF file
        rows = []

        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                for table in page.extract_tables():
                    for row in table:
                        row = [(c or "").replace("\n", " ").strip() for c in row]
                        # Skip header and empty rows
                        if row and row[0].isdigit():
                            rows.append(row)

        return [r[3].rstrip("(link)") for r in rows]

    def evaluate(self, pred_titles, gold_titles):

        def clean(title):
            title = unicodedata.normalize("NFKC", title)
            title = re.sub(r"\s*-\s*", "-", title)
            title = re.sub(r"\s+", " ", title).strip()
            return title.casefold()

        # Normalize and remove duplicates
        pred = list(dict.fromkeys(clean(t) for t in pred_titles if t.strip()))
        gold = list(dict.fromkeys(clean(t) for t in gold_titles if t.strip()))

        # Exact matching
        pred_set = set(pred)
        gold_set = set(gold)

        matches = pred_set & gold_set
        extra = pred_set - gold_set
        missed = gold_set - pred_set

        # Calculate metrics
        tp = len(matches)
        fp = len(extra)
        fn = len(missed)

        precision = round(tp / len(pred), 2) if pred else 0.0
        recall = round(tp / len(gold), 2) if gold else 0.0

        f1 = (
            round(2 * precision * recall / (precision + recall), 2)
            if precision + recall
            else 0.0
        )

        return {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "matches": sorted(matches),
            "extra": sorted(extra),
            "missed": sorted(missed),
        }


tr_inst = TextReader()
option = 1

match option:
    case 1:
        undermind_ai_path: str = (
            tr_inst.BASE_DIR / "results" / "2026_05_15" / "undermind_search_report.pdf"
        )

        undermind_ai_report_titiles: list = tr_inst.read_pdf_file(undermind_ai_path)

        res = tr_inst.evaluate(
            undermind_ai_report_titiles, tr_inst.FULL_KEEP_LIST_TITLES
        )

        print(
            f"PDF titles: {len(undermind_ai_report_titiles)} | Curated list: {len(tr_inst.FULL_KEEP_LIST_TITLES)}\n"
        )
        print(f"TP={res['tp']}  FP={res['fp']}  FN={res['fn']}")
        print(f"Precision: {res['precision']:.3f}")
        print(f"Recall:    {res['recall']:.3f}")
        print(f"F1:        {res['f1']:.3f}")

    case 2:
        semantic_scholar_path: str = (
            tr_inst.BASE_DIR
            / "results"
            / "2026_05_15"
            / "asta_paper_finder_report.json"
        )
        semantic_scholar_titles = tr_inst.read_json_file(semantic_scholar_path)

        semantic_scholar_titles = [
            tr_inst.TITLE_REPLACEMENTS.get(t, t) for t in semantic_scholar_titles
        ]

        res = tr_inst.evaluate(semantic_scholar_titles, tr_inst.FULL_KEEP_LIST_TITLES)

        print(
            f"JSON titles: {len(semantic_scholar_titles)} | Curated list: {len(tr_inst.FULL_KEEP_LIST_TITLES)}\n"
        )
        print(f"TP={res['tp']}  FP={res['fp']}  FN={res['fn']}")
        print(f"Precision: {res['precision']:.3f}")
        print(f"Recall:    {res['recall']:.3f}")
        print(f"F1:        {res['f1']:.3f}")
