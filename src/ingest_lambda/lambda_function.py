import base64
import json
import os
import uuid

import boto3


s3 = boto3.client("s3")

BUCKET_NAME = os.environ.get("BUCKET_NAME")


def build_response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body),
    }


def lambda_handler(event, context):
    if not BUCKET_NAME:
        raise ValueError(
            "BUCKET_NAME environment variable is not configured."
        )

    try:
        body = event.get("body")

        if body is None:
            return build_response(
                400,
                {
                    "message": "Request body is required."
                },
            )

        is_base64_encoded = event.get(
            "isBase64Encoded",
            False,
        )

        if is_base64_encoded:
            file_bytes = base64.b64decode(body)
        else:
            file_bytes = body.encode("utf-8")

        headers = {
            key.lower(): value
            for key, value in (
                event.get("headers") or {}
            ).items()
        }

        filename = headers.get(
            "x-file-name",
            "script.fdx",
        )

        if not filename.lower().endswith(".fdx"):
            return build_response(
                400,
                {
                    "message": "Only .fdx files are supported."
                },
            )

        safe_filename = os.path.basename(
            filename
        )

        unique_id = str(
            uuid.uuid4()
        )

        base_filename = os.path.splitext(
            safe_filename
        )[0]

        evaluation_id = (
            f"{unique_id}-"
            f"{base_filename}"
        )

        object_key = (
            f"scripts/"
            f"{evaluation_id}.fdx"
        )

        s3.put_object(
            Bucket=BUCKET_NAME,
            Key=object_key,
            Body=file_bytes,
            ContentType="application/xml",
        )

        return build_response(
            202,
            {
                "message": "Script accepted for evaluation.",
                "script_key": object_key,
                "evaluation_id": evaluation_id,
                "status": "processing",
            },
        )

    except Exception as exc:
        print(
            f"Failed to ingest script: "
            f"{type(exc).__name__}: {exc}"
        )

        return build_response(
            500,
            {
                "message": "Failed to ingest script."
            },
        )