"""
Generate answers using ground-truth FHIR data instead of agent retrieval.

This script loads questions from questions_answers_sql_fhir.csv, fetches the
ground-truth FHIR resources by ID from the GCP FHIR store, and calls the LLM
to generate answers. Output format matches run_agent.py for evaluation compatibility.
"""

import os
import ast
import json
import argparse
import pandas as pd
from tqdm import tqdm

from fhir_client import get_fhir_client
from utils import validate_config, return_resource_ids
from utils.core_utils import setup_api_keys, safe_llm_call, curate_input_dataset

# Ensure litellm is configured (suppress debug output)
import litellm
litellm.suppress_debug_info = True


# System prompt for answer generation (matches agent reasoning step)
ANSWER_GENERATION_SYSTEM = """You are a helpful assistant that answers questions about patient data based on retrieved FHIR resources.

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
- Be concise but complete."""


def load_skills_text(skills_file: str = None) -> str:
    """Load optional skills markdown text for system prompt augmentation."""
    if not skills_file:
        return ""
    try:
        with open(skills_file, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception as e:
        print(f"Warning: Failed to read skills file '{skills_file}': {e}")
        return ""


def fetch_ground_truth_resources(true_fhir_ids: dict) -> dict:
    """Fetch FHIR resources from GCP using ground-truth IDs."""
    if not true_fhir_ids or not isinstance(true_fhir_ids, dict):
        return {}

    client = get_fhir_client()
    retrieved = {}

    for resource_type, ids in true_fhir_ids.items():
        if not ids:
            continue
        ids = [ids] if isinstance(ids, str) else ids
        try:
            resources = client.get_resources_by_resource_ids(resource_type, ids)
            if resources:
                retrieved[resource_type] = resources
        except Exception as e:
            retrieved[resource_type] = [{"error": str(e)}]

    return retrieved


def format_resources_for_llm(resources: dict, max_items_per_type: int = 50) -> str:
    """Format FHIR resources as a string for LLM consumption."""
    if not resources:
        return "No FHIR resources provided."

    parts = []
    for resource_type, items in resources.items():
        if isinstance(items, list):
            display = items[:max_items_per_type]
            suffix = f" ... ({len(items) - max_items_per_type} more)" if len(items) > max_items_per_type else ""
        else:
            display = [items]
            suffix = ""
        try:
            parts.append(f"{resource_type} ({len(items) if isinstance(items, list) else 1} resource(s){suffix}):\n{json.dumps(display, indent=2, default=str)}")
        except (TypeError, ValueError):
            parts.append(f"{resource_type}: {str(display)}")

    return "\n\n".join(parts)


def generate_answer(
    row,
    model: str,
    base_url: str = None,
    skills_text: str = "",
    max_items_per_type: int = 50
) -> dict:
    """Generate answer for a single question using ground-truth FHIR data."""
    question_id = row["question_id"]
    question = row["question"]
    assumption = row.get("assumption", "")
    patient_fhir_id = row.get("patient_fhir_id", "")

    try:
        true_fhir_ids = row["true_fhir_ids"]
        if isinstance(true_fhir_ids, str):
            true_fhir_ids = ast.literal_eval(true_fhir_ids) if true_fhir_ids and true_fhir_ids != "{}" else {}
    except (ValueError, SyntaxError):
        true_fhir_ids = {}

    # Build context
    context_parts = []
    if patient_fhir_id:
        context_parts.append(f"Patient FHIR ID is {patient_fhir_id}.")
    if pd.notnull(assumption) and str(assumption).strip():
        context_parts.append(str(assumption))

    # Fetch ground-truth FHIR resources
    retrieved_resources = fetch_ground_truth_resources(true_fhir_ids)
    resources_str = format_resources_for_llm(retrieved_resources, max_items_per_type=max_items_per_type)

    # Build messages
    user_content = f"Question: {question}\n\nContext:\n" + "\n".join(context_parts)
    user_content += f"\n\nRetrieved FHIR resources (ground truth):\n{resources_str}"

    system_content = ANSWER_GENERATION_SYSTEM
    if skills_text:
        system_content += f"\n\nAdditional skill guidance:\n{skills_text}"

    messages = [
        {"role": "system", "content": system_content},
        {"role": "user", "content": user_content},
    ]

    # Call LLM
    try:
        final_message, error, usage_info = safe_llm_call(
            model=model,
            messages=messages,
            base_url=base_url,
        )
        if error:
            return {
                "question_id": question_id,
                "agent_answer": None,
                "agent_fhir_resources": return_resource_ids(retrieved_resources) if retrieved_resources else {},
                "trace": [],
                "usage": None,
                "error": error,
            }
        final_answer = final_message.content if final_message else ""
        return {
            "question_id": question_id,
            "agent_answer": final_answer,
            "agent_fhir_resources": return_resource_ids(retrieved_resources) if retrieved_resources else {},
            "trace": [
                {"role": "user", "content": user_content[:500] + "..." if len(user_content) > 500 else user_content},
                {"role": "assistant", "content": final_answer},
            ],
            "usage": usage_info,
            "error": None,
        }
    except Exception as e:
        return {
            "question_id": question_id,
            "agent_answer": None,
            "agent_fhir_resources": return_resource_ids(retrieved_resources) if retrieved_resources else {},
            "trace": [],
            "usage": None,
            "error": str(e),
        }


def save_results_json(df: pd.DataFrame, output_file: str):
    """Save DataFrame to JSON."""
    os.makedirs(os.path.dirname(output_file) or ".", exist_ok=True)
    records = df.to_dict("records")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2, default=str)


def main():
    parser = argparse.ArgumentParser(
        description="Generate answers using ground-truth FHIR data (no agent retrieval)."
    )
    parser.add_argument(
        "--input",
        type=str,
        default="final_dataset/questions_answers_sql_fhir.csv",
        help="Input CSV with questions and true_fhir_ids",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="output/answer_generation_ground_truth_results.json",
        help="Output JSON file path",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="o4-mini",
        help="Model for answer generation",
    )
    parser.add_argument(
        "--base_url",
        type=str,
        default=None,
        help="Base URL for vLLM (optional)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Limit number of questions to process (for testing)",
    )
    parser.add_argument(
        "--random",
        action="store_true",
        help="When used with --limit, sample randomly instead of taking first N",
    )
    parser.add_argument(
        "--include_empty",
        action="store_true",
        help="Include questions with empty true_fhir_ids (pass 'No resources' to LLM)",
    )
    parser.add_argument(
        "--save_interval",
        type=int,
        default=10,
        help="Save intermediate results every N rows",
    )
    parser.add_argument(
        "--max_items_per_type",
        type=int,
        default=20,
        help="Max FHIR resources per type to include in prompt (smaller is faster)",
    )
    parser.add_argument(
        "--skills_file",
        type=str,
        default=None,
        help="Optional path to a SKILLS.md file appended to the system prompt",
    )
    parser.add_argument(
        "--use_skills",
        action="store_true",
        help="Enable injecting SKILLS.md guidance into the system prompt",
    )
    args = parser.parse_args()

    # Setup
    if not setup_api_keys():
        raise ValueError(
            "API keys not found. Set OPENAI_API_KEY, GEMINI_API_KEY, or ANTHROPIC_API_KEY "
            "in config.yml or environment for your model provider."
        )
    validate_config(args.model, args.base_url)
    skills_text = ""
    if args.use_skills:
        skills_path = args.skills_file or "SKILLS.md"
        skills_text = load_skills_text(skills_path)
        if skills_text:
            print(f"Loaded skills guidance from: {skills_path}")
        else:
            print(f"Skills guidance enabled but no content loaded from: {skills_path}")
    else:
        print("Skills guidance disabled (run with --use_skills to enable).")

    # Load data
    df = pd.read_csv(args.input)
    df["true_fhir_ids"] = df["true_fhir_ids"].apply(
        lambda x: ast.literal_eval(x) if pd.notnull(x) and str(x).strip() else {}
    )

    # Filter to rows with non-empty true_fhir_ids (unless --include_empty)
    if args.include_empty:
        df_with_fhir = df.copy()
    else:
        df_with_fhir = df[df["true_fhir_ids"].apply(lambda d: isinstance(d, dict) and len(d) > 0)].copy()
    if args.limit:
        if args.random:
            df_with_fhir = df_with_fhir.sample(n=min(args.limit, len(df_with_fhir)), random_state=42)
        else:
            df_with_fhir = df_with_fhir.head(args.limit)

    # Sanitize output path for models with slashes (e.g. anthropic/claude-3-5-sonnet)
    output_json_file = args.output
    if "anthropic/" in args.model:
        output_json_file = output_json_file.replace("anthropic/", "")
    if "gemini/" in args.model:
        output_json_file = output_json_file.replace("gemini/", "")

    print(f"Processing {len(df_with_fhir)} questions with ground-truth FHIR data...")

    # Initialize output columns
    for col in ["agent_answer", "agent_fhir_resources", "trace", "usage", "error"]:
        if col not in df_with_fhir.columns:
            df_with_fhir[col] = None

    # Process each question
    for i, (idx, row) in enumerate(tqdm(df_with_fhir.iterrows(), total=len(df_with_fhir))):
        result = generate_answer(
            row,
            args.model,
            args.base_url,
            skills_text=skills_text,
            max_items_per_type=args.max_items_per_type
        )
        for key, value in result.items():
            if key != "question_id":
                df_with_fhir.at[idx, key] = value

        if (i + 1) % args.save_interval == 0:
            save_results_json(df_with_fhir, output_json_file)
            print(f"  Saved checkpoint at {i + 1} rows")

    # Output only processed rows (all have agent_answer or error) - not the full dataset
    # This avoids NaN for unprocessed rows and keeps the file smaller
    output_df = df_with_fhir.copy()

    # Add question_with_context for evaluation compatibility
    output_df["question_with_context"] = curate_input_dataset(output_df, add_patient_fhir_id=True)

    save_results_json(output_df, output_json_file)
    print(f"Results saved to {output_json_file}")
    print(f"  Total rows: {len(output_df)}")
    print(f"  With answers: {output_df['agent_answer'].notna().sum()}")


if __name__ == "__main__":
    main()
