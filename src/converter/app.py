import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List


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


def extract_text(element: ET.Element) -> str:
    """
    Extract all text contained inside an XML element.
    """
    return "".join(element.itertext()).strip()


def parse_fdx(fdx_path: str) -> Dict:
    """
    Parse a Final Draft .fdx screenplay and return structured screenplay data.

    The parser:
    - ignores non-screenplay/outline paragraphs
    - preserves screenplay paragraph types
    - groups content into scenes
    - keeps pre-scene content separately
    """

    tree = ET.parse(fdx_path)
    root = tree.getroot()

    screenplay_elements: List[Dict] = []

    for paragraph in root.findall(".//Paragraph"):
        paragraph_type = paragraph.attrib.get("Type")

        # Ignore outline/beat-board/metadata paragraphs that don't have
        # a recognised screenplay paragraph type.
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
            # Material such as "FADE IN:" before the first scene.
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

    screenplay = {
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

    return screenplay


def save_json(data: Dict, output_path: str) -> None:
    """
    Save structured screenplay data as JSON.
    """

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False,
        )


def lambda_handler(event, context):
    """
    Placeholder Lambda entry point.

    The AWS version will later read the FDX file from S3.
    Keeping an entry point here makes the converter logic reusable
    when deployed as a Lambda function.
    """

    return {
        "statusCode": 200,
        "body": json.dumps(
            {
                "message": "FDX converter Lambda is available."
            }
        ),
    }


if __name__ == "__main__":

    project_root = Path(__file__).resolve().parents[2]

    input_file = project_root / "examples" / "sample_script.fdx"
    output_file = project_root / "examples" / "sample_script.json"

    print(f"Reading screenplay: {input_file}")

    screenplay = parse_fdx(str(input_file))

    save_json(screenplay, str(output_file))

    print("Conversion complete.")
    print(
        f"Screenplay paragraphs: "
        f"{screenplay['metadata']['paragraph_count']}"
    )
    print(
        f"Scenes detected: "
        f"{screenplay['metadata']['scene_count']}"
    )
    print(
        f"Characters detected: "
        f"{screenplay['metadata']['character_count']}"
    )
    print(f"JSON saved to: {output_file}")