# Architecture

## Overview

The Film Script Evaluator is a serverless AWS application that accepts Final Draft (`.fdx`) screenplay files, converts them into structured JSON, evaluates the screenplay using Amazon Bedrock, stores the evaluation in Amazon S3, and exposes the result through an API.

The solution is designed as an asynchronous event-driven pipeline.

## High-Level Architecture

    Browser / API Client
            |
            | POST /scripts
            v
    Amazon API Gateway
            |
            v
    Ingest Lambda
            |
            | PutObject
            v
    S3: scripts/
            |
            | ObjectCreated
            v
    Converter Lambda
            |
            | FDX XML -> structured JSON
            v
    S3: converted/
            |
            | ObjectCreated
            v
    Evaluator Lambda
            |
            | Bedrock Converse API
            v
    Amazon Bedrock
            |
            | structured JSON evaluation
            v
    S3: evaluations/
            ^
            |
    Result Lambda
            ^
            |
    GET /evaluations/{id}
            |
            v
    Browser / API Client

## Components

### Amazon API Gateway

API Gateway exposes the application through two REST endpoints.

#### Submit screenplay

`POST /scripts`

Responsibilities:

- accepts the `.fdx` screenplay
- passes the request to the ingest Lambda
- returns HTTP `202 Accepted`
- returns a unique `evaluation_id`

#### Retrieve evaluation

`GET /evaluations/{id}`

Responsibilities:

- retrieves the current evaluation state
- returns HTTP `202` while processing
- returns HTTP `200` with the final evaluation when complete

## Ingest Lambda

The ingest Lambda is the entry point for uploaded screenplay files.

Responsibilities:

- validates that the uploaded filename ends with `.fdx`
- generates a unique identifier using UUID
- writes the original screenplay into S3
- returns the generated evaluation ID

Example S3 key:

`scripts/<evaluation-id>.fdx`

The function only receives permission to write objects into the `scripts/` prefix.

## Amazon S3

Amazon S3 is used as the storage layer and as the event source connecting processing stages.

The application uses three logical prefixes.

### scripts/

Stores original Final Draft screenplay files.

Example:

`scripts/1234-example.fdx`

### converted/

Stores normalized JSON screenplay data.

Example:

`converted/1234-example.json`

### evaluations/

Stores final Bedrock evaluation results.

Example:

`evaluations/1234-example_evaluation.json`

The bucket:

- blocks public access
- uses server-side encryption
- is managed through CloudFormation / SAM

## Converter Lambda

The converter Lambda is triggered automatically when an `.fdx` object is created under:

`scripts/`

Final Draft files are XML documents.

The converter parses screenplay paragraph types including:

- Scene Heading
- Action
- Character
- Dialogue
- Parenthetical
- Transition
- Shot
- General

Unsupported or non-screenplay paragraph types are ignored.

The function groups content into scenes and produces structured JSON containing:

- metadata
- character list
- preamble content
- scenes
- screenplay elements

The converted JSON is then written to:

`converted/<evaluation-id>.json`

## Evaluator Lambda

The evaluator Lambda is triggered automatically when a JSON object is created under:

`converted/`

Responsibilities:

1. read the converted screenplay from S3
2. transform structured screenplay JSON into compact text for the model
3. construct the evaluation prompt
4. invoke Amazon Bedrock
5. parse the response
6. validate the required evaluation fields
7. store the evaluation in S3

The Lambda is configured with:

- Runtime: Python 3.12
- Memory: 512 MB
- Timeout: 90 seconds

## Amazon Bedrock

Amazon Bedrock performs the AI screenplay evaluation.

The implementation uses the Bedrock Converse API.

Default model:

`amazon.nova-lite-v1:0`

The model ID is configurable through the CloudFormation parameter:

`BedrockModelId`

The evaluator uses a low temperature:

`0.2`

This is intended to encourage consistent analytical output.

## Evaluation Criteria

The model evaluates the screenplay in five categories.

### Plot Structure and Pacing

Includes:

- narrative structure
- setup
- conflict
- climax
- resolution
- pacing

### Character Development and Motivations

Includes:

- character goals
- motivations
- character arcs
- relationships
- emotional depth

### Dialogue and Interactions

Includes:

- dialogue naturalness
- character voice
- exposition
- quality of interactions
- contribution to story progression

### Subplots and Themes

Includes:

- subplot effectiveness
- thematic consistency
- relationship between subplots and main story

### Originality and Creativity

Includes:

- originality of premise
- creativity of scenes
- predictability
- memorable storytelling choices

Each category is scored from 1 to 10.

The model also returns:

- overall score
- summary
- strengths
- weaknesses
- detailed analysis
- top strengths
- priority improvements
- recommendation

## Result Lambda

The result Lambda provides access to completed evaluations.

It reads from:

`evaluations/`

If the evaluation file does not exist yet, the API returns:

`202 Processing`

Once the object exists, the function returns:

`200 Complete`

with the evaluation JSON.

The result Lambda only has:

- `s3:ListBucket`
- `s3:GetObject` for evaluation objects

## Event-Driven Pipeline

The application does not invoke each processing Lambda directly.

Instead, Amazon S3 events connect the stages.

### Stage 1

    API Gateway
        |
        v
    Ingest Lambda
        |
        v
    scripts/*.fdx

### Stage 2

    scripts/*.fdx
        |
        | S3 ObjectCreated event
        v
    Converter Lambda
        |
        v
    converted/*.json

### Stage 3

    converted/*.json
        |
        | S3 ObjectCreated event
        v
    Evaluator Lambda
        |
        v
    Amazon Bedrock
        |
        v
    evaluations/*_evaluation.json

This design keeps the stages independent and asynchronous.

## Asynchronous API Design

The screenplay is not evaluated inside the original upload request.

Instead:

1. the client uploads the screenplay
2. the API immediately returns `202 Accepted`
3. background AWS services process the script
4. the client polls the result endpoint
5. the completed evaluation is returned

This avoids holding a long-running HTTP request open while the AI model performs analysis.

## IAM and Security

Each Lambda uses its own execution role.

### Ingest Lambda

Allowed:

- `s3:PutObject` to `scripts/*`

### Converter Lambda

Allowed:

- `s3:GetObject` from `scripts/*`
- `s3:PutObject` to `converted/*`

### Evaluator Lambda

Allowed:

- `s3:GetObject` from `converted/*`
- `s3:PutObject` to `evaluations/*`
- Bedrock model invocation

### Result Lambda

Allowed:

- `s3:ListBucket`
- `s3:GetObject` from `evaluations/*`

This limits each service to the permissions required for its responsibility.

## Infrastructure as Code

The AWS infrastructure is defined in:

`template.yaml`

The template uses AWS SAM:

`AWS::Serverless-2016-10-31`

The template creates:

- S3 bucket
- API Gateway
- ingest Lambda
- converter Lambda
- evaluator Lambda
- result Lambda
- IAM roles and policies
- S3 event triggers
- API integrations
- environment variables

Deployment commands:

    sam validate --lint
    sam build
    sam deploy --guided

Future updates can use:

    sam deploy

## Web Interface

A lightweight frontend is included under:

`web/`

The frontend:

- allows `.fdx` file selection
- submits the screenplay to API Gateway
- receives an evaluation ID
- polls the result endpoint
- renders the returned evaluation as a report

The frontend uses only:

- HTML
- CSS
- JavaScript

No frontend framework is required.

## Design Rationale

### FDX to JSON conversion

The screenplay is converted before sending content to Bedrock because Final Draft XML contains formatting and structural information that is unnecessary for model evaluation.

The conversion stage produces cleaner and more predictable model input.

### S3 event triggers

S3 triggers allow the converter and evaluator stages to operate independently.

This reduces coupling between Lambda functions.

### Structured Bedrock output

The prompt requires valid JSON so that downstream systems do not need to parse free-form prose.

### Configurable model

The Bedrock model is controlled through an environment variable / CloudFormation parameter.

This allows model changes without changing the application architecture.

## Production Considerations

The technical challenge implementation is intentionally lightweight.

For a production system, possible improvements include:

- S3 presigned upload URLs
- Amazon Cognito authentication
- Amazon SQS between processing stages
- DynamoDB for persistent job state
- dead-letter queues
- retries
- CloudWatch alarms
- file size limits
- malware scanning
- model fallback
- automated integration tests
- rate limiting
- API usage plans

## Summary

The architecture demonstrates a complete event-driven AWS AI workflow:

    Upload
      ->
    API Gateway
      ->
    Lambda
      ->
    S3
      ->
    Lambda
      ->
    S3
      ->
    Lambda
      ->
    Amazon Bedrock
      ->
    S3
      ->
    API result retrieval
      ->
    Web report