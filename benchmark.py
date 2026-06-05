import csv
import time
from pathlib import Path

from analyzers import (
    count_words_nltk,
    count_words_regex,
    count_words_spacy,
    count_words_spacy_morph,
)
from stopwords import get_stopwords


PROJECT_DIR = Path(__file__).resolve().parent


def _format_top_words(counter, top_n):
    return ", ".join(f"{word}({count})" for word, count in counter.most_common(top_n))


def _print_table(rows, top_n):
    header = (
        f"{'метод':<12} | {'время':>10} | {'всего слов':>11} | "
        f"{'уникальных':>10} | top-{top_n}"
    )
    print(header)
    print("-" * len(header))

    for row in rows:
        print(
            f"{row['method']:<12} | "
            f"{row['time_seconds']:>10} | "
            f"{row['total_words']:>11} | "
            f"{row['unique_words']:>10} | "
            f"{row['top_words']}"
        )


def _save_csv(rows):
    results_dir = PROJECT_DIR / "results"
    results_dir.mkdir(exist_ok=True)

    csv_path = results_dir / "benchmark.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "method",
                "time_seconds",
                "total_words",
                "unique_words",
                "top_words",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nРезультат сохранен в файл: {csv_path}")


def run_benchmark(
    file_path,
    top_n,
    lang,
    use_morphology=False,
    text_lang="both",
    include_spacy_morph=True,
):
    stopwords = get_stopwords(lang)

    methods = [
        ("regex", lambda: count_words_regex(file_path, stopwords, use_morphology, text_lang)),
        ("nltk", lambda: count_words_nltk(file_path, stopwords, use_morphology, text_lang)),
        ("spacy", lambda: count_words_spacy(file_path, stopwords, lang, use_morphology, text_lang)),
    ]

    if include_spacy_morph and text_lang != "en":
        methods.append(("spacy_morph", lambda: count_words_spacy_morph(file_path, stopwords, text_lang)))

    rows = []

    for method_name, count_function in methods:
        start_time = time.perf_counter()

        try:
            counter = count_function()
            elapsed = time.perf_counter() - start_time

            rows.append(
                {
                    "method": method_name,
                    "time_seconds": f"{elapsed:.4f}",
                    "total_words": sum(counter.values()),
                    "unique_words": len(counter),
                    "top_words": _format_top_words(counter, top_n),
                }
            )
        except RuntimeError as error:
            # Ошибки зависимостей показываем в таблице, чтобы остальные методы могли выполниться.
            elapsed = time.perf_counter() - start_time
            rows.append(
                {
                    "method": method_name,
                    "time_seconds": f"{elapsed:.4f}",
                    "total_words": "-",
                    "unique_words": "-",
                    "top_words": f"Ошибка: {error}",
                }
            )

    status = "включен" if use_morphology else "выключен"
    print(f"Язык текста: {text_lang}")
    print(f"Язык стоп-слов: {lang}")
    print(f"Морфологический анализ: {status}")
    _print_table(rows, top_n)
    _save_csv(rows)
    return rows
