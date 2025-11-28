import argparse
import itertools
import json
import os
import random
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import timedelta
from pathlib import Path
from typing import Iterable, Tuple

from openai import OpenAI
from tqdm.auto import tqdm


BASE_DIR = Path(__file__).parent
MD_DIR = BASE_DIR / "md"
PROMPT_FILE = BASE_DIR / "prompt" / "compare.txt"
OUTPUT_DIR = BASE_DIR / "output"
ENV_FILE = BASE_DIR / ".env"

# Limit each guideline snippet to keep requests within model context limits.
MAX_GUIDELINE_CHARS = 1_000_000
DEFAULT_MODEL = "gpt-5-mini"
MAX_ATTEMPTS = 5
INITIAL_BACKOFF = 2.0
PARALLEL_WORKERS = 5


def load_env(dotenv_path: Path) -> None:
    if not dotenv_path.exists():
        raise FileNotFoundError(f"Missing .env file at {dotenv_path}")

    for line in dotenv_path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def sanitize_stem(stem: str) -> str:
    ascii_safe = re.sub(r"[^\w\-]+", "_", stem)
    ascii_safe = re.sub(r"_+", "_", ascii_safe).strip("_")
    return ascii_safe or "guideline"


def read_text(path: Path, limit: int | None = None) -> str:
    text = path.read_text(encoding="utf-8")
    if limit is not None and len(text) > limit:
        return text[:limit] + "\n\n...[truncated]..."
    return text


def build_prompt(compare_text: str, guideline_files: Iterable[Path]) -> str:
    sections = [compare_text.strip(), "Guideline excerpts:"]
    for file_path in guideline_files:
        content = read_text(file_path, MAX_GUIDELINE_CHARS)
        sections.append(f"### {file_path.name}\n{content.strip()}")
    return "\n\n".join(sections)


def request_comparison(
    client: OpenAI,
    model: str,
    compare_text: str,
    pair: Tuple[Path, Path],
) -> str:
    first, second = pair
    prompt = build_prompt(compare_text, [first, second])

    backoff = INITIAL_BACKOFF
    last_error: Exception | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an assistant that compares clinical guidelines.",
                    },
                    {"role": "user", "content": prompt},
                ],
            )

            output_text = ""
            if response.choices:
                output_text = response.choices[0].message.content or ""
            if not output_text:
                output_text = json.dumps(
                    response.model_dump(), ensure_ascii=False, indent=2
                )
            return output_text
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            if attempt == MAX_ATTEMPTS:
                raise
            sleep_for = backoff + random.uniform(0, backoff / 2)
            time.sleep(sleep_for)
            backoff *= 2

    # This should never happen due to raise above, but keeps type checkers happy.
    if last_error:
        raise last_error
    raise RuntimeError("Unknown error while requesting comparison.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compare guideline markdown files using the OpenAI API."
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"OpenAI model to use (default: {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=PARALLEL_WORKERS,
        help=f"Number of parallel API calls (default: {PARALLEL_WORKERS})",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    model = args.model
    workers = max(1, args.workers)

    load_env(ENV_FILE)
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError("OPENAI_API_KEY is not set in environment variables.")

    if not MD_DIR.exists():
        raise FileNotFoundError(f"Markdown directory not found: {MD_DIR}")

    compare_text = PROMPT_FILE.read_text(encoding="utf-8")

    md_files = sorted(MD_DIR.glob("*.md"))
    if not md_files:
        raise FileNotFoundError(f"No markdown files found in {MD_DIR}")

    combinations = list(itertools.combinations(md_files, 2))
    OUTPUT_DIR.mkdir(exist_ok=True)

    client = OpenAI(api_key=api_key)
    results: dict[Tuple[Path, Path], str] = {}

    start_time = time.perf_counter()
    errors: list[tuple[Tuple[Path, Path], Exception]] = []

    with ThreadPoolExecutor(max_workers=workers) as executor:
        future_to_pair = {
            executor.submit(request_comparison, client, model, compare_text, pair): pair
            for pair in combinations
        }
        with tqdm(total=len(combinations), desc="Comparing guidelines") as progress:
            for future in as_completed(future_to_pair):
                pair = future_to_pair[future]
                try:
                    results[pair] = future.result()
                except Exception as exc:  # noqa: BLE001
                    errors.append((pair, exc))
                    results[pair] = f"Request failed: {exc}"
                finally:
                    progress.update(1)

    elapsed = timedelta(seconds=time.perf_counter() - start_time)

    output_paths: list[Path] = []
    for first, second in combinations:
        output_text = results[(first, second)]
        first_stem = sanitize_stem(first.stem)
        second_stem = sanitize_stem(second.stem)
        output_file = OUTPUT_DIR / f"{first_stem}__{second_stem}.txt"
        output_file.write_text(output_text, encoding="utf-8")
        output_paths.append(output_file)

    combined_path = OUTPUT_DIR / "combined.txt"
    with combined_path.open("w", encoding="utf-8") as combined_fh:
        for idx, (first, second) in enumerate(combinations):
            output_text = results[(first, second)]
            header = f"{first.name} VS {second.name}"
            if idx > 0:
                combined_fh.write("\n----\n")
            combined_fh.write(f"{header}\n{output_text.strip()}\n")

    if errors:
        print(f"\nCompleted with {len(errors)} errors.")
        for pair, exc in errors:
            print(f" - {pair[0].name} & {pair[1].name}: {exc}")
    else:
        print("\nAll comparisons completed successfully.")

    print(f"Individual outputs written to: {OUTPUT_DIR}")
    print(f"Combined output written to: {combined_path}")
    print(f"Total elapsed time: {elapsed}")


if __name__ == "__main__":
    main()
