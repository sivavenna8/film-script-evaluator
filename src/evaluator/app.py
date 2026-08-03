import json
import os
from pathlib import Path
from typing import Dict, Any

import boto3


MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "")


def screenplay_to_text(screenplay: Dict[str, Any]) -> str:
    """
    Convert our structured screenplay JSON into a compact text representation
    suitable for an LLM.

    We keep screenplay semantics such as scene headings, character names,
    dialogue, actions, and parentheticals while avoiding unnecessary JSON syntax.
    """

    lines = []

    for item in screenplay.get("preamble", []):
        lines.append(item.get("text", ""))

    for scene in screenplay.get("scenes", []):
        heading = scene.get("heading", "")

        lines.append("")
        lines.append(f"SCENE {scene.get('scene_number')}: {heading}")

        for item in scene.get("content", []):
            paragraph_type = item.get("type", "")
            text = item.get("text", "")

            if not text:
                continue

            if paragraph_type == "Character":
                lines.append(f"\nCHARACTER: {text}")

            elif paragraph_type == "Dialogue":
                lines.append(f"DIALOGUE: {text}")

            elif paragraph_type == "Parenthetical":
                lines.append(f"PARENTHETICAL: {text}")

            elif paragraph_type == "Action":
                lines.append(f"ACTION: {text}")

            elif paragraph_type == "Transition":
                lines.append(f"TRANSITION: {text}")

            else:
                lines.append(f"{paragraph_type.upper()}: {text}")

    return "\n".join(lines).strip()


def load_prompt(prompt_path: str, screenplay_text: str) -> str:
    """
    Load the evaluation prompt and inject screenplay content.
    """

    with open(prompt_path, "r", encoding="utf-8") as file:
        template = file.read()

    return template.replace("{{SCREENPLAY}}", screenplay_text)


def extract_json(text: str) -> Dict[str, Any]:
    """
    Parse JSON returned by the model.

    The prompt requests raw JSON, but this function also handles cases where
    the model accidentally wraps the response in Markdown code fences.
    """

    cleaned = text.strip()

    if cleaned.startswith("```"):
        cleaned = cleaned.replace("```json", "", 1)
        cleaned = cleaned.replace("```", "", 1)

        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]

        cleaned = cleaned.strip()

    try:
        return json.loads(cleaned)

    except json.JSONDecodeError:
        # Attempt to recover the first complete-looking JSON object.
        start = cleaned.find("{")
        end = cleaned.rfind("}")

        if start == -1 or end == -1 or end <= start:
            raise ValueError("Bedrock response did not contain valid JSON.")

        return json.loads(cleaned[start:end + 1])


def validate_evaluation(evaluation: Dict[str, Any]) -> None:
    """
    Validate that the model returned the sections required by the challenge.
    """

    required_fields = [
        "overall_score",
        "summary",
        "plot_structure_and_pacing",
        "character_development_and_motivations",
        "dialogue_and_interactions",
        "subplots_and_themes",
        "originality_and_creativity",
        "top_strengths",
        "priority_improvements",
        "recommendation",
    ]

    missing_fields = [
        field for field in required_fields
        if field not in evaluation
    ]

    if missing_fields:
        raise ValueError(
            f"Evaluation is missing required fields: {missing_fields}"
        )

    category_fields = [
        "plot_structure_and_pacing",
        "character_development_and_motivations",
        "dialogue_and_interactions",
        "subplots_and_themes",
        "originality_and_creativity",
    ]

    for category in category_fields:
        score = evaluation[category].get("score")

        if not isinstance(score, (int, float)) or not 1 <= score <= 10:
            raise ValueError(
                f"Invalid score for {category}: {score}"
            )

    overall_score = evaluation.get("overall_score")

    if (
        not isinstance(overall_score, (int, float))
        or not 1 <= overall_score <= 10
    ):
        raise ValueError(
            f"Invalid overall score: {overall_score}"
        )


def evaluate_with_bedrock(
    prompt: str,
    model_id: str,
    region_name: str
) -> Dict[str, Any]:
    """
    Send the screenplay evaluation request to AWS Bedrock using
    the Bedrock Converse API.
    """

    if not model_id:
        raise ValueError(
            "BEDROCK_MODEL_ID environment variable is not configured."
        )

    client = boto3.client(
        "bedrock-runtime",
        region_name=region_name
    )

    response = client.converse(
        modelId=model_id,

        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "text": prompt
                    }
                ]
            }
        ],

        inferenceConfig={
            "temperature": 0.2,
            "maxTokens": 6000,
            "topP": 0.9,
        }
    )

    output_text = (
        response["output"]["message"]["content"][0]["text"]
    )

    evaluation = extract_json(output_text)

    validate_evaluation(evaluation)

    return evaluation


def evaluate_screenplay(
    screenplay: Dict[str, Any],
    prompt_path: str,
    model_id: str,
    region_name: str
) -> Dict[str, Any]:
    """
    Main evaluation pipeline.
    """

    screenplay_text = screenplay_to_text(screenplay)

    prompt = load_prompt(
        prompt_path,
        screenplay_text
    )

    evaluation = evaluate_with_bedrock(
        prompt=prompt,
        model_id=model_id,
        region_name=region_name,
    )

    return evaluation


def lambda_handler(event, context):
    """
    AWS Lambda handler.

    S3 integration will be added when we connect the complete pipeline.
    """

    return {
        "statusCode": 200,
        "body": json.dumps(
            {
                "message": "Film script evaluator Lambda is available."
            }
        ),
    }


if __name__ == "__main__":

    project_root = Path(__file__).resolve().parents[2]

    screenplay_file = (
        project_root
        / "examples"
        / "sample_script.json"
    )

    prompt_file = (
        project_root
        / "prompts"
        / "evaluation_prompt.txt"
    )

    output_file = (
        project_root
        / "examples"
        / "sample_evaluation.json"
    )

    region = os.environ.get(
        "AWS_REGION",
        "eu-west-2"
    )

    print(f"Loading screenplay: {screenplay_file}")

    with open(
        screenplay_file,
        "r",
        encoding="utf-8"
    ) as file:
        screenplay = json.load(file)

    screenplay_text = screenplay_to_text(screenplay)

    print(
        f"Prepared screenplay text: "
        f"{len(screenplay_text):,} characters"
    )

    print(f"AWS region: {region}")

    if not MODEL_ID:
        print()
        print(
            "BEDROCK_MODEL_ID is not configured yet."
        )
        print(
            "Preprocessing succeeded. "
            "Configure Bedrock before running the AI evaluation."
        )

    else:
        print(f"Bedrock model: {MODEL_ID}")
        print("Sending screenplay to AWS Bedrock...")

        evaluation = evaluate_screenplay(
            screenplay=screenplay,
            prompt_path=str(prompt_file),
            model_id=MODEL_ID,
            region_name=region,
        )

        with open(
            output_file,
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(
                evaluation,
                file,
                indent=2,
                ensure_ascii=False
            )

        print("Evaluation complete.")
        print(
            f"Overall score: "
            f"{evaluation['overall_score']}/10"
        )
        print(
            f"Result saved to: {output_file}"
        )