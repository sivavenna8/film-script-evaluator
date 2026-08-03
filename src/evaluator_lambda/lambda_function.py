import json
import os
import urllib.parse

import boto3


s3 = boto3.client("s3")
bedrock = boto3.client("bedrock-runtime")

BUCKET_NAME = os.environ.get(
    "BUCKET_NAME",
    "film-script-evaluator-shiv-2026"
)

MODEL_ID = os.environ.get(
    "BEDROCK_MODEL_ID",
    "amazon.nova-lite-v1:0"
)


def screenplay_to_text(screenplay):
    lines = []

    for item in screenplay.get("preamble", []):
        text = item.get("text", "")
        if text:
            lines.append(text)

    for scene in screenplay.get("scenes", []):
        lines.append("")
        lines.append(
            f"SCENE {scene.get('scene_number')}: "
            f"{scene.get('heading', '')}"
        )

        for item in scene.get("content", []):
            paragraph_type = item.get("type", "")
            text = item.get("text", "")

            if not text:
                continue

            if paragraph_type == "Character":
                lines.append(f"CHARACTER: {text}")
            elif paragraph_type == "Dialogue":
                lines.append(f"DIALOGUE: {text}")
            elif paragraph_type == "Parenthetical":
                lines.append(f"PARENTHETICAL: {text}")
            elif paragraph_type == "Action":
                lines.append(f"ACTION: {text}")
            elif paragraph_type == "Transition":
                lines.append(f"TRANSITION: {text}")
            else:
                lines.append(
                    f"{paragraph_type.upper()}: {text}"
                )

    return "\n".join(lines).strip()


def build_prompt(screenplay_text):
    return f"""
You are an expert film script analyst.

Evaluate the screenplay below using these five criteria:

1. Plot Structure and Pacing
2. Character Development and Motivations
3. Dialogue and Interactions
4. Subplots and Themes
5. Originality and Creativity

Rules:
- Base the evaluation only on the screenplay.
- Do not invent events or motivations.
- Be constructive and specific.
- Mention strengths and weaknesses.
- Return valid JSON only.
- Do not use Markdown or code fences.

Return exactly this JSON structure:

{{
  "overall_score": 0,
  "summary": "",
  "plot_structure_and_pacing": {{
    "score": 0,
    "strengths": [],
    "weaknesses": [],
    "analysis": ""
  }},
  "character_development_and_motivations": {{
    "score": 0,
    "strengths": [],
    "weaknesses": [],
    "analysis": ""
  }},
  "dialogue_and_interactions": {{
    "score": 0,
    "strengths": [],
    "weaknesses": [],
    "analysis": ""
  }},
  "subplots_and_themes": {{
    "score": 0,
    "strengths": [],
    "weaknesses": [],
    "analysis": ""
  }},
  "originality_and_creativity": {{
    "score": 0,
    "strengths": [],
    "weaknesses": [],
    "analysis": ""
  }},
  "top_strengths": [],
  "priority_improvements": [],
  "recommendation": ""
}}

Each category score and overall_score must be from 1 to 10.

SCREENPLAY:

{screenplay_text}
""".strip()


def extract_json(text):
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
        start = cleaned.find("{")
        end = cleaned.rfind("}")

        if start == -1 or end == -1:
            raise ValueError(
                "Bedrock response did not contain valid JSON."
            )

        return json.loads(
            cleaned[start:end + 1]
        )


def validate_evaluation(evaluation):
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

    missing = [
        field
        for field in required_fields
        if field not in evaluation
    ]

    if missing:
        raise ValueError(
            f"Missing evaluation fields: {missing}"
        )


def lambda_handler(event, context):
    record = event["Records"][0]["s3"]

    source_bucket = record["bucket"]["name"]
    source_key = urllib.parse.unquote_plus(
        record["object"]["key"]
    )

    response = s3.get_object(
        Bucket=source_bucket,
        Key=source_key,
    )

    screenplay = json.loads(
        response["Body"].read().decode("utf-8")
    )

    screenplay_text = screenplay_to_text(
        screenplay
    )

    prompt = build_prompt(
        screenplay_text
    )

    bedrock_response = bedrock.converse(
        modelId=MODEL_ID,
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
        },
    )

    output_text = (
        bedrock_response["output"]
        ["message"]
        ["content"][0]
        ["text"]
    )

    evaluation = extract_json(
        output_text
    )

    validate_evaluation(
        evaluation
    )

    filename = os.path.basename(
        source_key
    )

    base_name = os.path.splitext(
        filename
    )[0]

    output_key = (
        f"evaluations/"
        f"{base_name}_evaluation.json"
    )

    s3.put_object(
        Bucket=BUCKET_NAME,
        Key=output_key,
        Body=json.dumps(
            evaluation,
            indent=2,
            ensure_ascii=False,
        ).encode("utf-8"),
        ContentType="application/json",
    )

    return {
        "statusCode": 200,
        "body": json.dumps(
            {
                "message": "Evaluation completed.",
                "source": source_key,
                "output": output_key,
                "overall_score": evaluation[
                    "overall_score"
                ],
            }
        ),
    }