# Film Script Evaluator

**A serverless, event-driven AI pipeline that converts Final Draft screenplays into structured evaluations using Python, AWS and Amazon Bedrock.**

A client uploads an `.fdx` screenplay and immediately receives an evaluation ID. The system preserves screenplay semantics while converting XML to normalized JSON, evaluates the structured script asynchronously with an LLM, validates the model response and exposes the finished report through a REST API and lightweight web interface.

## Why it exists

Screenplays are long, structured documents that do not fit cleanly into a single synchronous model request. This project separates ingestion, conversion, evaluation and retrieval so each stage has a clear responsibility and the client does not remain blocked while AI processing completes.

## What it does

- Accepts `.fdx` uploads through API Gateway and returns `202 Accepted`
- Preserves scenes, action, characters, dialogue and screenplay metadata during XML-to-JSON conversion
- Uses S3 events to trigger independent conversion and evaluation stages
- Invokes Amazon Bedrock through the Converse API with a configurable model
- Validates structured JSON output across five screenplay dimensions
- Stores source files, normalized scripts and evaluations in private encrypted S3 storage
- Provides a polling API and browser interface for retrieving the final report

## Architecture

```text
Client
  |
  v
API Gateway -> Ingest Lambda -> S3 scripts/
                                  |
                                  v
                         Converter Lambda -> S3 converted/
                                               |
                                               v
                                      Evaluator Lambda -> Amazon Bedrock
                                               |
                                               v
                                         S3 evaluations/
                                               |
                                               v
Client <- API Gateway <- Result Lambda
```

## Tech stack

- **Language:** Python 3.12
- **AI:** Amazon Bedrock, Converse API, Amazon Nova Lite, structured model outputs
- **AWS:** Lambda, API Gateway, S3, IAM
- **Infrastructure:** AWS SAM and CloudFormation
- **Interface:** HTML, CSS and JavaScript
- **Quality:** converter/evaluator tests, example inputs and documented deployment validation

## Engineering highlights

- **Asynchronous API design:** decouples upload from model latency using an evaluation ID and polling contract.
- **Event-driven processing:** S3 object events move the screenplay through independent pipeline stages.
- **Domain-aware parsing:** normalizes Final Draft XML while preserving screenplay-specific structure.
- **Reliable LLM integration:** constrains the prompt, uses a low temperature and validates the expected JSON schema before storage.
- **Least-privilege IAM:** each Lambda receives access only to the S3 prefixes and Bedrock actions it needs.
- **Infrastructure as code:** the API, functions, encrypted bucket, notifications and permissions are reproducible through SAM/CloudFormation.
- **Explicit production trade-offs:** the documentation identifies authentication, presigned uploads, queues, retries, status persistence and observability as the next hardening steps.

## Application Flow

### 1. Script submission

A client submits a Final Draft screenplay through:

`POST /scripts`

The request body contains the `.fdx` file and the original filename is provided using the `x-file-name` header.

The ingest Lambda:

1. validates that the file is an `.fdx` screenplay
2. generates a unique evaluation ID
3. stores the original file in the S3 `scripts/` prefix
4. returns HTTP `202 Accepted`

Example response:

    {
      "message": "Script accepted for evaluation.",
      "script_key": "scripts/<evaluation-id>.fdx",
      "evaluation_id": "<evaluation-id>",
      "status": "processing"
    }

### 2. FDX conversion

Uploading a file to:

`scripts/*.fdx`

triggers the converter Lambda.

Final Draft files are XML documents containing screenplay-specific structures.

The converter preserves screenplay semantics including:

- Scene Heading
- Action
- Character
- Dialogue
- Parenthetical
- Transition
- Shot
- General

It removes unsupported or non-screenplay paragraph types and groups screenplay content into scenes.

Example converted structure:

    {
      "metadata": {
        "source_format": "fdx",
        "paragraph_count": 474,
        "scene_count": 29,
        "character_count": 23
      },
      "characters": [],
      "preamble": [],
      "scenes": []
    }

The converted screenplay is saved to:

`converted/<evaluation-id>.json`

### 3. AI evaluation

Creating a JSON file in:

`converted/*.json`

automatically triggers the evaluator Lambda.

The Lambda:

1. reads the structured screenplay from S3
2. converts the screenplay JSON into compact model-friendly text
3. builds the evaluation prompt
4. invokes Amazon Bedrock using the Converse API
5. validates the returned JSON structure
6. stores the evaluation in S3

The default model is:

`amazon.nova-lite-v1:0`

The model ID is configurable through the `BedrockModelId` CloudFormation parameter.

The evaluation is saved as:

`evaluations/<evaluation-id>_evaluation.json`

## Evaluation Output

Each screenplay receives an overall score from 1 to 10.

The following five categories are also scored from 1 to 10:

### Plot Structure and Pacing

Evaluates:

- narrative structure
- setup, conflict, climax and resolution
- pacing
- rushed or slow sections

### Character Development and Motivations

Evaluates:

- character goals
- motivations
- character arcs
- relationships
- emotional depth

### Dialogue and Interactions

Evaluates:

- naturalness of dialogue
- distinct character voices
- exposition
- interaction quality
- whether dialogue advances the story

### Subplots and Themes

Evaluates:

- subplot effectiveness
- relationship to the main story
- thematic consistency
- integration of themes

### Originality and Creativity

Evaluates:

- originality of premise
- creative storytelling choices
- predictability
- memorable scenes and ideas

Example output:

    {
      "overall_score": 6,
      "summary": "...",
      "plot_structure_and_pacing": {
        "score": 7,
        "strengths": [],
        "weaknesses": [],
        "analysis": ""
      },
      "character_development_and_motivations": {
        "score": 6,
        "strengths": [],
        "weaknesses": [],
        "analysis": ""
      },
      "dialogue_and_interactions": {
        "score": 5,
        "strengths": [],
        "weaknesses": [],
        "analysis": ""
      },
      "subplots_and_themes": {
        "score": 6,
        "strengths": [],
        "weaknesses": [],
        "analysis": ""
      },
      "originality_and_creativity": {
        "score": 7,
        "strengths": [],
        "weaknesses": [],
        "analysis": ""
      },
      "top_strengths": [],
      "priority_improvements": [],
      "recommendation": ""
    }

## Result Retrieval

The client can retrieve an evaluation through:

`GET /evaluations/{evaluation_id}`

While processing, the API returns:

    {
      "status": "processing",
      "evaluation_id": "<evaluation-id>",
      "message": "Evaluation is not ready yet."
    }

Once the evaluation is complete:

    {
      "status": "complete",
      "evaluation_id": "<evaluation-id>",
      "evaluation": {
        "overall_score": 6
      }
    }

This creates an asynchronous workflow:

    POST screenplay
          |
          v
    202 Accepted
          |
          v
    background processing
          |
          v
    GET evaluation
          |
          +--> 202 processing
          |
          +--> 200 complete

## Web Interface

A lightweight browser interface is included under:

`web/`

It uses plain HTML, CSS and JavaScript.

No frontend framework or build process is required.

The interface allows a reviewer to:

1. choose an `.fdx` file
2. upload it through API Gateway
3. view processing progress
4. automatically poll the result endpoint
5. view the final screenplay evaluation as a report

Run it locally with:

    python -m http.server 8080 -d web

Then open:

`http://localhost:8080`

## Project Structure

    film-script-evaluator/
    |
    |-- docs/
    |
    |-- examples/
    |   |-- sample_script.fdx
    |   |-- sample_script.json
    |   `-- sample_evaluation.json
    |
    |-- prompts/
    |   `-- evaluation_prompt.txt
    |
    |-- src/
    |   |
    |   |-- converter/
    |   |   `-- app.py
    |   |
    |   |-- evaluator/
    |   |   `-- app.py
    |   |
    |   |-- ingest_lambda/
    |   |   `-- lambda_function.py
    |   |
    |   |-- converter_lambda/
    |   |   `-- lambda_function.py
    |   |
    |   |-- evaluator_lambda/
    |   |   `-- lambda_function.py
    |   |
    |   `-- result_lambda/
    |       `-- lambda_function.py
    |
    |-- tests/
    |
    |-- web/
    |   |-- index.html
    |   |-- styles.css
    |   `-- app.js
    |
    |-- template.yaml
    |-- samconfig.toml
    |-- requirements.txt
    |-- .gitignore
    `-- README.md

## Prerequisites

The following are required:

- AWS account
- AWS CLI v2
- AWS SAM CLI
- Python 3.12
- Amazon Bedrock access in the deployment region

The project has been tested using:

- AWS Region: `eu-west-2`
- Python: `3.12`
- Amazon Bedrock model: `Amazon Nova Lite`

## AWS Authentication

Configure the AWS CLI before deployment.

Example:

    aws configure

Use the appropriate credentials for your AWS account.

Recommended region:

`eu-west-2`

Never store AWS credentials inside the project or source code.

## Deployment

### 1. Validate the SAM template

    sam validate --lint

### 2. Build the application

    sam build

### 3. Deploy the application

For the first deployment:

    sam deploy --guided

Example values:

- Stack Name: `film-script-evaluator-stack`
- AWS Region: `eu-west-2`
- ScriptBucketName: choose a globally unique S3 bucket name
- BedrockModelId: `amazon.nova-lite-v1:0`

Allow SAM to create the required IAM roles when prompted.

Future deployments can use:

    sam deploy

## Infrastructure Created

The SAM / CloudFormation stack creates:

- private encrypted S3 bucket
- API Gateway REST API
- ingest Lambda
- FDX converter Lambda
- Bedrock evaluator Lambda
- result retrieval Lambda
- Lambda execution roles
- least-privilege S3 permissions
- Bedrock invocation permission
- S3 event notifications
- API Gateway integrations

## S3 Data Layout

The application uses three logical prefixes:

    scripts/
    converted/
    evaluations/

Example:

    scripts/
      1234-example.fdx

    converted/
      1234-example.json

    evaluations/
      1234-example_evaluation.json

## API Usage

### Upload a screenplay

Example using curl:

    curl -X POST "<API-ENDPOINT>/scripts" \
      -H "Content-Type: application/octet-stream" \
      -H "x-file-name: screenplay.fdx" \
      --data-binary "@screenplay.fdx"

Example response:

    {
      "message": "Script accepted for evaluation.",
      "script_key": "scripts/1234-screenplay.fdx",
      "evaluation_id": "1234-screenplay",
      "status": "processing"
    }

### Retrieve the evaluation

    curl "<API-ENDPOINT>/evaluations/1234-screenplay"

## Security

The application follows several basic security principles.

### Private S3 storage

Public access to the script bucket is blocked.

### Encryption

S3 objects are encrypted at rest using server-side encryption.

### Least-Privilege Lambda Permissions

Each Lambda receives only the permissions required for its role.

Ingest Lambda:

- `s3:PutObject` to `scripts/`

Converter Lambda:

- `s3:GetObject` from `scripts/`
- `s3:PutObject` to `converted/`

Evaluator Lambda:

- `s3:GetObject` from `converted/`
- `s3:PutObject` to `evaluations/`
- Bedrock model invocation

Result Lambda:

- `s3:ListBucket`
- `s3:GetObject` from `evaluations/`

### Credentials

AWS credentials are never embedded in source code.

### API Authentication

For ease of assessment, the current API endpoint is unauthenticated.

For a production deployment, the API should be protected using a mechanism such as:

- Amazon Cognito
- IAM authorization
- API keys and usage plans
- custom authorization

## Prompt Engineering

The evaluation prompt explicitly requires the model to:

- analyse all five requested screenplay dimensions
- base findings only on the provided screenplay
- avoid inventing scenes or motivations
- provide strengths and weaknesses
- provide concrete analysis
- return structured JSON
- use scores from 1 to 10

A low temperature is used:

`temperature = 0.2`

This encourages more consistent analytical responses.

The development prompt is available in:

`prompts/evaluation_prompt.txt`

## Design Decisions

### Why Convert FDX to JSON?

Final Draft files contain XML, formatting information and screenplay semantics.

Normalizing the screenplay before evaluation:

- reduces irrelevant XML
- preserves screenplay structure
- keeps scenes and dialogue identifiable
- provides cleaner input to the model
- makes the pipeline easier to extend

### Why Use an Asynchronous Workflow?

AI evaluation can take several seconds.

Instead of keeping the original HTTP request open while the full pipeline runs, the upload API immediately returns:

`202 Accepted`

The client then retrieves the result separately.

This separates ingestion from processing and improves reliability.

### Why Use the Amazon Bedrock Converse API?

The Converse API provides a consistent interface for supported Bedrock foundation models.

The model can therefore be changed through configuration without redesigning the evaluator Lambda.

## Current Limitations

The assessment implementation intentionally keeps the scope focused.

Current limitations include:

- `.fdx` files only
- no authentication on the demo API
- direct API Gateway file upload
- no persistent job-status database
- no retry queue or dead-letter queue
- no human screenplay reviewer workflow

For larger production workloads, script uploads would typically use an S3 presigned URL rather than transferring large files directly through API Gateway.

Possible production improvements include:

- Amazon SQS between processing stages
- DynamoDB for job status
- retry and dead-letter handling
- Amazon Cognito authentication
- CloudWatch alarms
- presigned uploads
- model selection or fallback
- automated integration tests

## End-to-End Test

The following sequence has been tested successfully:

1. Upload `.fdx` through API Gateway
2. Ingest Lambda stores source script
3. S3 triggers converter Lambda
4. Converter creates structured JSON
5. S3 triggers evaluator Lambda
6. Evaluator invokes Amazon Bedrock
7. Evaluation is stored in S3
8. Result endpoint retrieves evaluation
9. Web interface displays the evaluation report

## Cleanup

To remove resources created by the SAM deployment:

    sam delete --stack-name film-script-evaluator-stack

Review S3 contents before deletion if evaluation files need to be retained.

## Technical Challenge Coverage

This project demonstrates:

- AWS serverless architecture
- event-driven data processing
- Final Draft `.fdx` parsing
- Amazon Bedrock integration
- prompt engineering
- API Gateway design
- secure S3 usage
- IAM permissions
- Infrastructure as Code with AWS SAM / CloudFormation
- lightweight frontend integration

## Frontend Configuration

The frontend API endpoint is intentionally kept outside source control.

After deploying the AWS stack, copy:

    web/config.example.js

to:

    web/config.js

Then set the `API_BASE` value to the API Gateway base URL returned by the deployment.

Example:

    window.APP_CONFIG = {
        API_BASE: "https://YOUR_API_ID.execute-api.eu-west-2.amazonaws.com/prod"
    };

`web/config.js` is excluded from Git because deployment endpoints are environment-specific.

## Deployment Configuration

Local `samconfig.toml` files are also excluded from source control because they contain environment-specific deployment settings.

A safe example configuration is included as:

    samconfig.toml.example

For a new AWS account, use:

    sam validate --lint
    sam build
    sam deploy --guided

During guided deployment, provide a globally unique value for:

    ScriptBucketName