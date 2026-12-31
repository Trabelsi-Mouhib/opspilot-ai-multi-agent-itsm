import time
from pathlib import Path
from typing import Literal
import pandas as pd
from pydantic import BaseModel, Field
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
from langchain_ollama import ChatOllama

from backend.app.agents.ticket_triage import triage_app, MODEL_NAME

N_SAMPLES = 30
RANDOM_SEED = 42
RESULTS_PATH = Path("eval/results_triage.csv")

CategoryType = Literal[
    "Fileservice",
    "Support general",
    "Software",
    "O365",
    "Active Directory",
    "Computer-Services",
    "EOL",
]


class BaselineOutput(BaseModel):
    category: CategoryType = Field(description="Exact IT support ticket category.")


llm = ChatOllama(model=MODEL_NAME, temperature=0)
baseline_llm = llm.with_structured_output(BaselineOutput)


def run_single_agent_baseline(ticket_text: str) -> str:
    prompt = f"""Classify the following IT support ticket into exactly one category:
Fileservice, Support general, Software, O365, Active Directory, Computer-Services, or EOL.

Ticket:
{ticket_text}
"""
    res: BaselineOutput = baseline_llm.invoke(prompt)
    return res.category


def compute_metrics(y_true: list[str], y_pred: list[str]) -> dict:
    acc = accuracy_score(y_true, y_pred)
    prec, rec, f1, _ = precision_recall_fscore_support(
        y_true, y_pred, average="macro", zero_division=0
    )
    return {
        "accuracy": round(acc * 100, 2),
        "macro_precision": round(prec * 100, 2),
        "macro_recall": round(rec * 100, 2),
        "macro_f1": round(f1 * 100, 2),
    }


def main():
    X_test = pd.read_csv("data/raw/tickets/X_test.csv")
    y_test = pd.read_csv("data/raw/tickets/y_test.csv")
    df = X_test.merge(y_test, on="id").sample(n=N_SAMPLES, random_state=RANDOM_SEED)

    rows = []
    print(f"Running evaluation on {N_SAMPLES} real Zenodo tickets (model: {MODEL_NAME})...\n")

    for i, (_, row) in enumerate(df.iterrows(), start=1):
        ticket_id = row["id"]
        text = str(row["text"])
        truth = str(row["category_truth"])

        # 1. Single-Agent Baseline
        t0 = time.perf_counter()
        try:
            base_pred = run_single_agent_baseline(text)
        except Exception:
            base_pred = "ERROR"
        base_time = time.perf_counter() - t0

        # 2. Multi-Agent LangGraph (Classifier -> RAG -> Synthesizer)
        t1 = time.perf_counter()
        try:
            ma_res = triage_app.invoke({"ticket_text": text})
            ma_pred = ma_res["category"]
            sla_target = str(ma_res["final_recommendation"].get("sla_target", ""))
            sla_grounded = "n/a" not in sla_target.lower() and len(sla_target.strip()) > 0
            sources = ", ".join(Path(s).name for s in [d["source"] for d in ma_res["retrieved_docs"]])
        except Exception:
            ma_pred = "ERROR"
            sla_target = "ERROR"
            sla_grounded = False
            sources = ""
        ma_time = time.perf_counter() - t1

        print(
            f"[{i:02d}/{N_SAMPLES}] ID={ticket_id} | Truth={truth:<17} | "
            f"Base={base_pred:<17} ({base_time:.1f}s) | "
            f"Multi={ma_pred:<17} ({ma_time:.1f}s) | SLA_OK={sla_grounded}"
        )

        rows.append(
            {
                "id": ticket_id,
                "truth": truth,
                "baseline_pred": base_pred,
                "baseline_latency_s": round(base_time, 2),
                "multi_agent_pred": ma_pred,
                "multi_agent_latency_s": round(ma_time, 2),
                "sla_target": sla_target,
                "sla_grounded": sla_grounded,
                "rag_sources": sources,
            }
        )

    res_df = pd.DataFrame(rows)
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    res_df.to_csv(RESULTS_PATH, index=False)

    base_metrics = compute_metrics(res_df["truth"].tolist(), res_df["baseline_pred"].tolist())
    ma_metrics = compute_metrics(res_df["truth"].tolist(), res_df["multi_agent_pred"].tolist())

    print("\n" + "=" * 65)
    print("EVALUATION SUMMARY (30 REAL ZENODO TICKETS)")
    print("=" * 65)
    print(f"Single-Agent Baseline : {base_metrics} | Avg Latency: {res_df['baseline_latency_s'].mean():.2f}s")
    print(f"Multi-Agent LangGraph : {ma_metrics} | Avg Latency: {res_df['multi_agent_latency_s'].mean():.2f}s")
    print(f"RAG SLA Grounded Rate : {res_df['sla_grounded'].mean() * 100:.1f}%")
    print(f"\nDetailed results saved to: {RESULTS_PATH}")


if __name__ == "__main__":
    main()