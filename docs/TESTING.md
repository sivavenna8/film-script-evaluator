# Testing

## Overview

The Film Script Evaluator was tested at multiple levels:

- local Python unit tests
- AWS SAM template validation
- AWS SAM build
- direct Amazon Bedrock invocation
- S3 event-driven processing
- API Gateway submission
- result retrieval API
- browser-based end-to-end evaluation

## Unit Tests

The project includes tests for:

- FDX screenplay parsing
- scene grouping
- character extraction
- evaluation schema validation
- missing required fields
- invalid evaluation scores

Run:

    python -m pytest -v

Expected result:

    4 passed

Latest test result:

    tests/test_converter.py::test_parse_fdx_groups_scene_and_character PASSED
    tests/test_evaluator.py::test_valid_evaluation_passes PASSED
    tests/test_evaluator.py::test_missing_required_field_fails PASSED
    tests/test_evaluator.py::test_invalid_score_fails PASSED

## SAM Validation

The AWS SAM / CloudFormation template was validated using:

    sam validate --lint

Expected result:

    template.yaml is a valid SAM Template

## SAM Build

The serverless application was built using:

    sam build

The build packages:

- IngestFunction
- ConverterFunction
- EvaluatorFunction
- ResultFunction

Expected result:

    Build Succeeded

## Local FDX Conversion Test

The provided example screenplay was converted locally using:

    python src/converter/app.py

Observed result:

- screenplay paragraphs: 474
- scenes detected: 29
- characters detected: 23
- JSON output successfully created

Output:

    examples/sample_script.json

## Local Bedrock Evaluation Test

The local evaluator was tested against Amazon Bedrock using:

    python src/evaluator/app.py

Model:

    amazon.nova-lite-v1:0

Region:

    eu-west-2

Observed result:

- Bedrock invocation succeeded
- structured JSON evaluation returned
- overall screenplay score produced
- evaluation stored locally

Output:

    examples/sample_evaluation.json

## S3 Converter Lambda Test

A fresh screenplay file was uploaded to:

    scripts/

S3 automatically triggered the converter Lambda.

Observed output:

    converted/sample_script_test.json

This confirmed the following pipeline stage:

    S3 upload
        ->
    Converter Lambda
        ->
    converted JSON

## Full S3 / Bedrock Pipeline Test

A new screenplay object was uploaded as:

    scripts/full_pipeline_test.fdx

The following files were created automatically:

    converted/full_pipeline_test.json

and:

    evaluations/full_pipeline_test_evaluation.json

This confirmed the event-driven processing sequence:

    FDX upload
        ->
    Converter Lambda
        ->
    JSON
        ->
    Evaluator Lambda
        ->
    Amazon Bedrock
        ->
    evaluation JSON

## API Gateway Submission Test

The deployed API was tested by submitting an FDX file using HTTP POST.

Example:

    curl -X POST "<API-ENDPOINT>/scripts" \
      -H "Content-Type: application/octet-stream" \
      -H "x-file-name: api_test_script.fdx" \
      --data-binary "@examples/sample_script.fdx"

Observed response:

    {
      "message": "Script accepted for evaluation.",
      "script_key": "scripts/<uuid>-api_test_script.fdx",
      "evaluation_id": "<uuid>-api_test_script",
      "status": "processing"
    }

The API correctly returned:

    HTTP 202 Accepted

## End-to-End API Pipeline Test

After submitting the screenplay through API Gateway, the following objects were created automatically:

    scripts/<evaluation-id>.fdx

    converted/<evaluation-id>.json

    evaluations/<evaluation-id>_evaluation.json

This confirmed that the complete deployed application worked without manually invoking any Lambda functions.

## Result API Test

The result endpoint was tested using:

    GET /evaluations/{evaluation_id}

Example:

    curl "<API-ENDPOINT>/evaluations/<evaluation-id>"

When processing was complete, the endpoint returned:

    {
      "status": "complete",
      "evaluation_id": "<evaluation-id>",
      "evaluation": {
        "overall_score": 6,
        ...
      }
    }

The result included:

- overall score
- summary
- plot structure and pacing
- character development and motivations
- dialogue and interactions
- subplots and themes
- originality and creativity
- top strengths
- priority improvements
- recommendation

## Browser Interface Test

The lightweight frontend was started locally using:

    python -m http.server 8080 -d web

The application was opened at:

    http://localhost:8080

Test sequence:

1. selected the sample `.fdx` screenplay
2. clicked Evaluate Script
3. screenplay uploaded through API Gateway
4. processing state displayed in the browser
5. frontend polled the result endpoint
6. completed evaluation returned
7. evaluation report rendered successfully

This confirmed the browser-to-AWS-to-Bedrock workflow.

## Result Lambda Permission Test

During browser testing, the result Lambda initially returned HTTP 500 while polling for an evaluation that had not yet been created.

CloudWatch logs identified the missing permission:

    s3:ListBucket

The Result Lambda IAM policy was updated to include:

    s3:ListBucket

on the application bucket, while retaining:

    s3:GetObject

only for:

    evaluations/*

After redeployment, processing requests correctly returned a processing state until the evaluation object became available.

This test also verified the usefulness of:

- CloudWatch logs
- least-privilege IAM debugging
- incremental SAM deployments

## Final Verification Commands

Before submission, the following commands should succeed:

    sam validate --lint

    sam build

    python -m pytest -v

Expected:

    valid SAM template

    Build Succeeded

    4 passed

## Tested Architecture

The following complete path has been verified:

    Browser / API Client
            |
            v
    API Gateway
            |
            v
    Ingest Lambda
            |
            v
    S3 scripts/
            |
            v
    Converter Lambda
            |
            v
    S3 converted/
            |
            v
    Evaluator Lambda
            |
            v
    Amazon Bedrock
            |
            v
    S3 evaluations/
            |
            v
    Result Lambda
            |
            v
    API Gateway
            |
            v
    Browser evaluation report