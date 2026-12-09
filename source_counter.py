import os
from datetime import date
import glob
import json


def count_elements_in_file(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read().strip()

    if not content:
        return 0

    # First, try parsing the entire file as a single JSON document
    try:
        data = json.loads(content)

        if isinstance(data, list):
            return len(data)

        # A single JSON object counts as one element
        if isinstance(data, dict):
            return 1

        return 0

    except json.JSONDecodeError:
        pass

    # If the entire file isn't valid JSON, treat it as JSONL
    element_count = 0

    for line_number, line in enumerate(content.splitlines(), start=1):
        line = line.strip()

        if not line:
            continue

        try:
            data = json.loads(line)

            if isinstance(data, list):
                element_count += len(data)
            elif isinstance(data, dict):
                element_count += 1

        except json.JSONDecodeError:
            print(
                f"Warning: Invalid JSON in {os.path.basename(file_path)}, "
                f"line {line_number}"
            )

    return element_count


def count_elements_in_results():
    today_date_str = date.today().strftime("%Y_%m_%d")
    today_date_str = (
        "2026_05_15"  # For testing purposes, you can set a specific date here
    )

    target_dir = f"results/{today_date_str}"
    search_pattern = os.path.join(target_dir, f"*{today_date_str}.jsonl")

    print(f"Searching in directory: {target_dir}")
    print(f"Using pattern: {search_pattern}")

    matching_files = glob.glob(search_pattern)

    if not matching_files:
        print(
            f"No files found matching the pattern "
            f"'{search_pattern}' for today's date."
        )
        return

    total_elements_found = 0

    for target_file_path in matching_files:
        filename = os.path.basename(target_file_path)

        print(f"\n--- Processing file: {filename} ---")

        try:
            element_count = count_elements_in_file(target_file_path)

            print(f"File: {filename} | Element Count: {element_count}")

            total_elements_found += element_count

        except (FileNotFoundError, PermissionError, OSError) as e:
            print(f"Error reading file {filename}: {e}")

    print("\n=========================================")
    print(f"Total elements found across all matching files: {total_elements_found}")


if __name__ == "__main__":
    count_elements_in_results()
