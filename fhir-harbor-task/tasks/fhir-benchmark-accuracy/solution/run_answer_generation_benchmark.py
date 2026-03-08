# /// script
# dependencies = [
#   "google-auth>=2.35.0",
#   "requests>=2.32.0",
#   "litellm>=1.75.8",
# ]
# ///

import argparse
import ast
import json
import os
import random
from pathlib import Path

import litellm
from google.auth import default
from google.auth.transport.requests import AuthorizedSession

litellm.suppress_debug_info = True
litellm.drop_params = True

SYSTEM_PROMPT = """You are a helpful assistant that answers questions about patient data based on retrieved FHIR resources.

You will be given:
1. A question about a patient
2. Context (patient FHIR ID, assumptions)
3. Retrieved FHIR resources (ground truth data)

Your task: Analyze the FHIR resources and provide a direct, accurate answer to the question.

Guidelines:
- Provide answers in the same format as the data (e.g., dates as dates, numbers as numbers).
- If multiple values match, list them all.
- If you cannot find the answer in the provided data, clearly state that you cannot find the information.
- Do not guess or infer beyond what the data shows.
- Be concise but complete.
"""


class FHIRClient:
    def __init__(self):
        project = os.getenv("FHIR_PROJECT_ID", "").strip()
        location = os.getenv("FHIR_LOCATION", "").strip()
        dataset = os.getenv("FHIR_DATASET_ID", "").strip()
        store = os.getenv("FHIR_STORE_ID", "").strip()
        missing = [
            key for key, value in {
                "FHIR_PROJECT_ID": project,
                "FHIR_LOCATION": location,
                "FHIR_DATASET_ID": dataset,
                "FHIR_STORE_ID": store,
            }.items() if not value
        ]
        if missing:
            raise ValueError("Missing FHIR env vars: " + ", ".join(missing))

        creds, _ = default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
        self.session = AuthorizedSession(creds)
        self.base = (
            "https://healthcare.googleapis.com/v1"
            f"/projects/{project}/locations/{location}/datasets/{dataset}"
            f"/fhirStores/{store}/fhir"
        )

    def get_resources_by_ids(self, resource_type: str, ids: list[str]) -> list[dict]:
        if not ids:
            return []
        query = ",".join(ids)
        url = f"{self.base}/{resource_type}?_id={query}&_count=1000"
        resources: list[dict] = []

        while True:
            response = self.session.get(url)
            response.raise_for_status()
            payload = response.json()
            for entry in payload.get("entry", []):
                resource = entry.get("resource", {})
                resource.pop("meta", None)
                resource.pop("text", None)
                resources.append(resource)

            next_url = None
            for link in payload.get("link", []):
                if link.get("relation") == "next":
                    next_url = link.get("url")
                    break
            if not next_url:
                break
            url = next_url

        return resources


def parse_true_fhir_ids(value) -> dict:
    if isinstance(value, dict):
        return value
    if not value:
        return {}
    if isinstance(value, str):
        try:
            return ast.literal_eval(value)
        except Exception:
            return {}
    return {}


def format_resources(resources: dict, max_items: int = 50) -> str:
    if not resources:
        return "No FHIR resources provided."
    blocks = []
    for resource_type, items in resources.items():
        if not isinstance(items, list):
            items = [items]
        shown = items[:max_items]
        suffix = ""
        if len(items) > max_items:
            suffix = f" ... ({len(items) - max_items} more)"
        blocks.append(
            f"{resource_type} ({len(items)} resource(s){suffix}):\n"
            + json.dumps(shown, indent=2, default=str)
        )
    return "\n\n".join(blocks)


def call_llm(model: str, question: str, patient_fhir_id: str, assumption: str, resources: dict):
    context = []
    if patient_fhir_id:
        context.append(f"Patient FHIR ID is {patient_fhir_id}.")
    if assumption:
        context.append(assumption)

    user_prompt = (
        f"Question: {question}\n\nContext:\n" + "\n".join(context)
        + "\n\nRetrieved FHIR resources (ground truth):\n"
        + format_resources(resources)
    )

    response = litellm.completion(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.0,
    )
    message = response.choices[0].message.content.strip()
    usage = {
        "prompt_tokens": getattr(response.usage, "prompt_tokens", None),
        "completion_tokens": getattr(response.usage, "completion_tokens", None),
        "total_tokens": getattr(response.usage, "total_tokens", None),
    }
    return message, usage


def load_questions(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("questions.json must be a list")
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate benchmark answers with ground-truth FHIR IDs")
    parser.add_argument("--input", type=str, required=True)
    parser.add_argument("--output", type=str, required=True)
    parser.add_argument("--model", type=str, default="anthropic/claude-sonnet-4-20250514")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--random", type=str, default="false")
    args = parser.parse_args()

    rows = load_questions(Path(args.input))
    random_flag = str(args.random).strip().lower() == "true"

    if args.limit and args.limit > 0:
        if random_flag:
            random.seed(42)
            rows = random.sample(rows, k=min(args.limit, len(rows)))
        else:
            rows = rows[: args.limit]

    client = FHIRClient()
    out: list[dict] = []

    for row in rows:
        qid = str(row.get("question_id", ""))
        question = str(row.get("question", ""))
        assumption = str(row.get("assumption", "") or "")
        patient_fhir_id = str(row.get("patient_fhir_id", "") or "")
        true_answer = str(row.get("true_answer", "") or "")
        true_ids = parse_true_fhir_ids(row.get("true_fhir_ids", {}))

        retrieved = {}
        try:
            for rtype, ids in true_ids.items():
                if isinstance(ids, str):
                    ids = [ids]
                elif not isinstance(ids, list):
                    ids = []
                if not ids:
                    continue
                try:
                    retrieved[rtype] = client.get_resources_by_ids(rtype, ids)
                except Exception as e:
                    retrieved[rtype] = [{"error": str(e)}]

            answer, usage = call_llm(args.model, question, patient_fhir_id, assumption, retrieved)
            error = None
        except Exception as e:
            answer, usage, error = "", None, str(e)

        out.append(
            {
                "question_id": qid,
                "question": question,
                "assumption": assumption,
                "patient_fhir_id": patient_fhir_id,
                "true_answer": true_answer,
                "true_fhir_ids": true_ids,
                "agent_answer": answer,
                "agent_fhir_resources": {
                    k: [r.get("id") for r in v if isinstance(r, dict) and r.get("id")]
                    for k, v in retrieved.items()
                },
                "usage": usage,
                "error": error,
            }
        )

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(out)} generated answers to {out_path}")


if __name__ == "__main__":
    main()
