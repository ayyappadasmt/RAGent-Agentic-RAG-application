
import asyncio
import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

import pandas as pd
from dotenv import load_dotenv
from openai import AsyncOpenAI
from ragas.llms import llm_factory

from ragas.llms import llm_factory
from ragas.embeddings import HuggingFaceEmbeddings
from ragas.metrics.collections import (
    Faithfulness,
    AnswerRelevancy,
    ContextPrecision,
    ContextRecall,
)

from app.core.config import get_settings
from app.rag.workflow import ask


BASE_DIR = Path(__file__).resolve().parents[1]
DATASET_PATH = BASE_DIR / "evaluation" / "dataset.json"
RESULTS_DIR = BASE_DIR / "evaluation" / "results"

load_dotenv(BASE_DIR / ".env")
settings = get_settings()

logger = logging.getLogger(__name__)


def load_dataset():
    """Load manually verified evaluation questions."""

    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        dataset = json.load(file)

    if not dataset:
        raise ValueError("Evaluation dataset is empty.")

    for index, item in enumerate(dataset):
        if not item.get("question") or not item.get("reference"):
            raise ValueError(
                f"Dataset entry {index} must contain question and reference."
            )

    return dataset


def initialize_evaluator():
    """Initialize the RAGAS judge and embedding model."""

    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is missing.")

    if not settings.ragas_model:
        raise RuntimeError("RAGAS_MODEL is missing.")

    client = AsyncOpenAI(
    api_key=settings.groq_api_key,
    base_url="https://api.groq.com/openai/v1",
)

    judge_llm = llm_factory(
        model=settings.ragas_model,
        provider="openai",
        client=client,
        temperature=0,
    )

    # Use the same embedding model as the production RAG pipeline.
    judge_embeddings = HuggingFaceEmbeddings(
        model=settings.embedding_model,
        device="cpu",
        normalize_embeddings=True,
    )

    metrics = {
        "faithfulness": Faithfulness(llm=judge_llm),
        "answer_relevancy": AnswerRelevancy(
            llm=judge_llm,
            embeddings=judge_embeddings,
        ),
        "context_precision": ContextPrecision(llm=judge_llm),
        "context_recall": ContextRecall(llm=judge_llm),
    }

    return metrics


async def score_response(metrics, question, answer, contexts, reference):
    """Calculate all four RAGAS metrics for one response."""

    inputs = {
        "user_input": question,
        "response": answer,
        "retrieved_contexts": contexts,
        "reference": reference,
    }

    results = {}

    metric_inputs = {
        "faithfulness": {
            "user_input": inputs["user_input"],
            "response": inputs["response"],
            "retrieved_contexts": inputs["retrieved_contexts"],
        },
        "answer_relevancy": {
            "user_input": inputs["user_input"],
            "response": inputs["response"],
        },
        "context_precision": {
            "user_input": inputs["user_input"],
            "retrieved_contexts": inputs["retrieved_contexts"],
            "reference": inputs["reference"],
        },
        "context_recall": {
            "user_input": inputs["user_input"],
            "retrieved_contexts": inputs["retrieved_contexts"],
            "reference": inputs["reference"],
        },
    }

    for name, metric in metrics.items():
        try:
            result = await metric.ascore(**metric_inputs[name])
            results[name] = result.value

        except Exception as exc:
            logger.exception("RAGAS metric failed: %s", name)
            results[name] = None
            results[f"{name}_error"] = str(exc)

    return results


async def run_evaluation():
    dataset = load_dataset()
    metrics = initialize_evaluator()

    evaluation_results = []

    print(f"\nStarting RAGAS evaluation: {len(dataset)} questions\n")

    for index, item in enumerate(dataset, start=1):

        question = item["question"]
        reference = item["reference"]

        print(f"[{index}/{len(dataset)}] Evaluating: {question}")

        try:
            # Run the actual production RAGent pipeline.
            response = ask(question)

            # This benchmark evaluates the private knowledge-base RAG path.
            if response["source_used"] != "private_kb":
                evaluation_results.append({
                    "question": question,
                    "reference": reference,
                    "response": response.get("answer", ""),
                    "source_used": response["source_used"],
                    "status": "skipped_non_kb_route",
                    "faithfulness": None,
                    "answer_relevancy": None,
                    "context_precision": None,
                    "context_recall": None,
                })

                print(
                    f"  Skipped: pipeline used {response['source_used']}"
                )
                continue

            contexts = [
                doc.page_content
                for doc in response.get("kb_docs", [])
                if doc.page_content.strip()
            ]

            if not contexts:
                raise ValueError("No retrieved KB contexts were returned.")

            answer = response["answer"]

            scores = await score_response(
                metrics=metrics,
                question=question,
                answer=answer,
                contexts=contexts,
                reference=reference,
            )

            row = {
                "question": question,
                "reference": reference,
                "response": answer,
                "source_used": response["source_used"],
                "retrieved_contexts": contexts,
                "status": "completed",
                **scores,
            }

            evaluation_results.append(row)

            print(
                f"  Faithfulness: {scores['faithfulness']}"
            )
            print(
                f"  Answer Relevancy: {scores['answer_relevancy']}"
            )
            print(
                f"  Context Precision: {scores['context_precision']}"
            )
            print(
                f"  Context Recall: {scores['context_recall']}"
            )

        except Exception as exc:
            logger.exception("Evaluation failed for question: %s", question)

            evaluation_results.append({
                "question": question,
                "reference": reference,
                "source_used": "error",
                "status": "failed",
                "error": str(exc),
                "faithfulness": None,
                "answer_relevancy": None,
                "context_precision": None,
                "context_recall": None,
            })

    # Only completed KB evaluations contribute to aggregate scores.
    completed = [
        row for row in evaluation_results
        if row["status"] == "completed"
    ]

    metric_names = [
        "faithfulness",
        "answer_relevancy",
        "context_precision",
        "context_recall",
    ]

    summary = {}

    for metric in metric_names:
        valid_scores = [
            row[metric]
            for row in completed
            if isinstance(row.get(metric), (int, float))
        ]

        summary[metric] = (
            round(mean(valid_scores), 4)
            if valid_scores else None
        )

    summary["total_questions"] = len(dataset)
    summary["completed"] = len(completed)
    summary["skipped"] = sum(
        row["status"] == "skipped_non_kb_route"
        for row in evaluation_results
    )
    summary["failed"] = sum(
        row["status"] == "failed"
        for row in evaluation_results
    )
    summary["evaluated_at"] = datetime.now(timezone.utc).isoformat()

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Individual question-level report.
    csv_path = RESULTS_DIR / f"ragas_results_{timestamp}.csv"
    pd.DataFrame(evaluation_results).to_csv(
        csv_path,
        index=False,
        encoding="utf-8",
    )

    # Aggregate evaluation report.
    json_path = RESULTS_DIR / f"ragas_summary_{timestamp}.json"

    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(
            {
                "summary": summary,
                "results": evaluation_results,
            },
            file,
            indent=4,
            ensure_ascii=False,
        )

    print("\n========== RAGAS EVALUATION SUMMARY ==========")

    for metric, score in summary.items():
        print(f"{metric}: {score}")

    print("\nReports generated:")
    print(csv_path)
    print(json_path)


if __name__ == "__main__":
    asyncio.run(run_evaluation())
