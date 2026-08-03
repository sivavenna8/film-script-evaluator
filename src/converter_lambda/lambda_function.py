import json
import os
import urllib.parse
import xml.etree.ElementTree as ET

import boto3


s3 = boto3.client("s3")

VALID_PARAGRAPH_TYPES = {
    "Scene Heading",
    "Action",
    "Character",
    "Dialogue",
    "Parenthetical",
    "Transition",
    "Shot",
    "General",
}


def extract_text(element):
    return "".join(element.itertext()).strip()


def parse_fdx_bytes(fdx_bytes):
    root = ET.fromstring(fdx_bytes)

    screenplay_elements = []

    for paragraph in root.findall(".//Paragraph"):
        paragraph_type = paragraph.attrib.get("Type")

        if paragraph_type not in VALID_PARAGRAPH_TYPES:
            continue

        text_parts = []

        for text_element in paragraph.findall("./Text"):
            text = extract_text(text_element)

            if text:
                text_parts.append(text)

        text = " ".join(text_parts).strip()

        if not text:
            continue

        screenplay_elements.append(
            {
                "type": paragraph_type,
                "text": text,
            }
        )

    scenes = []
    preamble = []
    current_scene = None

    for element in screenplay_elements:
        if element["type"] == "Scene Heading":
            if current_scene is not None:
                scenes.append(current_scene)

            current_scene = {
                "scene_number": len(scenes) + 1,
                "heading": element["text"],
                "content": [],
            }

        elif current_scene is None:
            preamble.append(element)

        else:
            current_scene["content"].append(element)

    if current_scene is not None:
        scenes.append(current_scene)

    characters = sorted(
        {
            element["text"]
            for element in screenplay_elements
            if element["type"] == "Character"
        }
    )

    return {
        "metadata": {
            "source_format": "fdx",
            "paragraph_count": len(screenplay_elements),
            "scene_count": len(scenes),
            "character_count": len(characters),
        },
        "characters": characters,
        "preamble": preamble,
        "scenes": scenes,
    }


def lambda_handler(event, context):
    bucket = os.environ.get(
        "BUCKET_NAME",
        "film-script-evaluator-shiv-2026"
    )

    record = event["Records"][0]["s3"]

    source_bucket = record["bucket"]["name"]
    source_key = urllib.parse.unquote_plus(
        record["object"]["key"]
    )

    if not source_key.lower().endswith(".fdx"):
        return {
            "statusCode": 400,
            "body": json.dumps(
                {
                    "message": "Only .fdx files are supported.",
                    "key": source_key,
                }
            ),
        }

    response = s3.get_object(
        Bucket=source_bucket,
        Key=source_key,
    )

    fdx_bytes = response["Body"].read()

    screenplay = parse_fdx_bytes(fdx_bytes)

    filename = os.path.basename(source_key)
    output_name = os.path.splitext(filename)[0] + ".json"
    output_key = f"converted/{output_name}"

    s3.put_object(
        Bucket=bucket,
        Key=output_key,
        Body=json.dumps(
            screenplay,
            indent=2,
            ensure_ascii=False,
        ).encode("utf-8"),
        ContentType="application/json",
    )

    return {
        "statusCode": 200,
        "body": json.dumps(
            {
                "message": "FDX conversion completed.",
                "source": source_key,
                "output": output_key,
                "paragraph_count": screenplay["metadata"]["paragraph_count"],
                "scene_count": screenplay["metadata"]["scene_count"],
                "character_count": screenplay["metadata"]["character_count"],
            }
        ),
    }