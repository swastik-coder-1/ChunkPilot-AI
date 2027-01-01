import argparse
import json
import time

from pathlib import Path
from statistics import mean, median
from api_client import login_for_evaluation, authenticated_json
from urllib.parse import urlencode
from urllib.error import HTTPError, URLError


BASE_URL = "http://127.0.0.1:8000"
BASE_DIR = Path(__file__).parent


def normalize(text):
    return " ".join(text.lower().split())


def is_relevant(result, expected):

    metadata = result["metadata"]

    return (
        metadata.get("filename") == expected["filename"]
        and metadata.get("page_number") == expected["page_number"]
        and normalize(expected["expected_text"])
        in normalize(result["text"])
    )


def fetch_results(question, mode, token):

    query = urlencode({
        "q": question,
        "mode": mode
    })

    start = time.perf_counter()

    data = authenticated_json(
        f"/search?{query}",
        token
    )

    latency = time.perf_counter() - start

    if data.get("mode") != mode:
        raise ValueError("Unexpected retrieval mode")

    return data["results"][:6], latency

def calculate_metrics(cases):

    total = len(cases)

    if total == 0:
        return {}

    ranks = [case["rank"] for case in cases]

    latencies = [
        case["latency_seconds"]
        for case in cases
    ]

    return {
        "total_questions": total,

        "hit_at_1": sum(
            rank == 1 for rank in ranks
        ) / total,

        "hit_at_3": sum(
            1 <= rank <= 3 for rank in ranks
        ) / total,

        "hit_at_6": sum(
            1 <= rank <= 6 for rank in ranks
        ) / total,

        "mrr_at_6": mean(
            1 / rank if rank else 0
            for rank in ranks
        ),

        "average_latency_seconds": mean(latencies),

        "median_latency_seconds": median(latencies)
    }


def evaluate(questions_file, output_file, mode):

    with open(
        BASE_DIR / questions_file,
        encoding="utf-8"
    ) as file:
        questions = json.load(file)

    if not questions:
        raise ValueError("Evaluation dataset is empty")

    print(f"Retrieval mode: {mode}")
    token = login_for_evaluation()

    # Warm-up request excluded from evaluation
    print("Warming up retrieval pipeline...")
    fetch_results(questions[0]["question"], mode, token)

    cases = []

    for item in questions:

        results, latency = fetch_results(
            item["question"],
            mode,
            token
        )

        rank = 0

        for index, result in enumerate(results, start=1):

            if is_relevant(result, item):
                rank = index
                break

        cases.append({
            "question": item["question"],
            "query_type": item.get(
                "query_type", "unspecified"
            ),
            "rank": rank,
            "latency_seconds": latency
        })

        print(f"Question: {item['question']}")
        print(f"Rank: {rank or 'Not found'}")
        print(f"Latency: {latency:.3f} seconds")
        print("-" * 50)

    metrics = calculate_metrics(cases)
    metrics["mode"] = mode

    metrics["by_query_type"] = {}

    query_types = sorted({
        case["query_type"]
        for case in cases
    })

    for query_type in query_types:

        matching_cases = [
            case for case in cases
            if case["query_type"] == query_type
        ]

        metrics["by_query_type"][query_type] = (
            calculate_metrics(matching_cases)
        )

    print("\nRETRIEVAL EVALUATION RESULTS")
    print(json.dumps(metrics, indent=4))

    with open(
        BASE_DIR / output_file,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            {
                **metrics,
                "cases": cases
            },
            file,
            indent=4
        )


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--questions",
        default="questions.json"
    )

    parser.add_argument(
        "--output",
        default="baseline_results.json"
    )

    parser.add_argument(
        "--mode",
        choices=["semantic", "hybrid", "adaptive", "reranked"],
        default="semantic"
    )

    args = parser.parse_args()

    try:
        evaluate(
            args.questions,
            args.output,
            args.mode
        )

    except HTTPError as error:
        raise SystemExit(
            f"API request failed: HTTP {error.code} "
            f"- {error.reason}"
        )
    
    except URLError as error:
        raise SystemExit(
            f"Could not reach the FastAPI server: {error}"
        )