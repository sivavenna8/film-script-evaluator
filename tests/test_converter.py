import os
import tempfile

from src.converter.app import parse_fdx


SAMPLE_FDX = """<?xml version="1.0" encoding="UTF-8"?>
<FinalDraft>
  <Content>
    <Paragraph Type="Scene Heading">
      <Text>INT. OFFICE - DAY</Text>
    </Paragraph>
    <Paragraph Type="Action">
      <Text>A quiet office.</Text>
    </Paragraph>
    <Paragraph Type="Character">
      <Text>ALICE</Text>
    </Paragraph>
    <Paragraph Type="Dialogue">
      <Text>Hello.</Text>
    </Paragraph>
  </Content>
</FinalDraft>
"""


def test_parse_fdx_groups_scene_and_character():
    with tempfile.NamedTemporaryFile(
        mode="w",
        suffix=".fdx",
        delete=False,
        encoding="utf-8",
    ) as temp_file:
        temp_file.write(SAMPLE_FDX)
        temp_path = temp_file.name

    try:
        result = parse_fdx(temp_path)

        assert result["metadata"]["scene_count"] == 1
        assert result["metadata"]["character_count"] == 1
        assert "ALICE" in result["characters"]

        assert result["scenes"][0]["heading"] == "INT. OFFICE - DAY"
        assert result["scenes"][0]["content"][0]["type"] == "Action"

    finally:
        os.remove(temp_path)