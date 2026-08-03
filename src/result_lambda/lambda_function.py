import json
import os

import boto3
from botocore.exceptions import ClientError


s3 = boto3.client("s3")

BUCKET_NAME = os.environ.get("BUCKET_NAME")


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*"
        },
        "body": json.dumps(body),
    }


def lambda_handler(event, context):
    if not BUCKET_NAME:
        return response(
            500,
            {"message": "BUCKET_NAME is not configured."}
        )

    path_parameters = event.get("pathParameters") or {}
    evaluation_id = path_parameters.get("id")

    if not evaluation_id:
        return response(
            400,
            {"message": "Evaluation ID is required."}
        )

    # Prevent path traversal / accidental folder access
    if "/" in evaluation_id or "\\" in evaluation_id:
        return response(
            400,
            {"message": "Invalid evaluation ID."}
        )

    object_key = (
        f"evaluations/"
        f"{evaluation_id}_evaluation.json"
    )

    try:
        result = s3.get_object(
            Bucket=BUCKET_NAME,
            Key=object_key,
        )

        evaluation = json.loads(
            result["Body"].read().decode("utf-8")
        )

        return response(
            200,
            {
                "status": "complete",
                "evaluation_id": evaluation_id,
                "evaluation": evaluation,
            }
        )

    except ClientError as exc:
        error_code = exc.response.get(
            "Error",
            {}
        ).get(
            "Code"
        )

        if error_code in (
            "NoSuchKey",
            "404",
        ):
            return response(
                202,
                {
                    "status": "processing",
                    "evaluation_id": evaluation_id,
                    "message": "Evaluation is not ready yet."
                }
            )

        print(
            f"S3 error: "
            f"{type(exc).__name__}: {exc}"
        )

        return response(
            500,
            {
                "message": "Unable to retrieve evaluation."
            }
        )