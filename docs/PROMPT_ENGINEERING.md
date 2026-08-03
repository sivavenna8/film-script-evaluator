# Prompt Engineering

## Overview

The Film Script Evaluator uses a structured prompt to guide Amazon Bedrock when analysing screenplay content.

The prompt is designed to produce:

- consistent evaluations
- coverage of all required assessment categories
- structured machine-readable JSON
- balanced strengths and weaknesses
- analysis grounded only in the screenplay provided

The evaluation prompt is used by the evaluator Lambda before invoking Amazon Bedrock.

## Evaluation Goals

The AI model evaluates each screenplay across five required dimensions:

1. Plot Structure and Pacing
2. Character Development and Motivations
3. Dialogue and Interactions
4. Subplots and Themes
5. Originality and Creativity

Each category receives a score from 1 to 10.

The model also produces:

- overall score
- executive summary
- strengths
- weaknesses
- detailed category analysis
- top strengths
- priority improvements
- final recommendation

## Prompt Design

The prompt begins by assigning the model a clear role:

    You are an expert film script analyst.

This helps frame the model response as screenplay analysis rather than general summarization.

The prompt then explicitly lists the five areas that must be analysed.

This reduces the chance that the model focuses heavily on one screenplay dimension while ignoring others.

## Evaluation Instructions

The prompt instructs the model to evaluate:

### Plot Structure and Pacing

The model considers:

- overall narrative structure
- setup
- conflict
- climax
- resolution
- pacing between scenes
- sections that feel rushed or slow

### Character Development and Motivations

The model considers:

- clarity of character goals
- consistency of motivations
- character arcs
- relationships between major characters
- emotional depth

### Dialogue and Interactions

The model considers:

- naturalness of dialogue
- distinctiveness of character voices
- whether dialogue advances plot or character
- quality of character interactions
- unnecessary exposition

### Subplots and Themes

The model considers:

- effectiveness of subplots
- relationship between subplots and the main story
- clarity and consistency of themes
- whether themes emerge naturally

### Originality and Creativity

The model considers:

- originality of the premise
- creativity of scenes and situations
- predictability
- distinctive storytelling choices
- memorable elements

## Grounding Rules

The model is instructed to base the evaluation only on the screenplay provided.

The prompt includes rules such as:

- do not invent events
- do not invent characters
- do not invent scenes
- do not invent motivations
- be constructive and specific
- mention strengths as well as weaknesses
- refer to concrete screenplay moments where useful

These instructions are intended to reduce unsupported or hallucinated analysis.

## Structured Output

The model is required to return JSON only.

The expected structure is:

    {
      "overall_score": 0,
      "summary": "",
      "plot_structure_and_pacing": {
        "score": 0,
        "strengths": [],
        "weaknesses": [],
        "analysis": ""
      },
      "character_development_and_motivations": {
        "score": 0,
        "strengths": [],
        "weaknesses": [],
        "analysis": ""
      },
      "dialogue_and_interactions": {
        "score": 0,
        "strengths": [],
        "weaknesses": [],
        "analysis": ""
      },
      "subplots_and_themes": {
        "score": 0,
        "strengths": [],
        "weaknesses": [],
        "analysis": ""
      },
      "originality_and_creativity": {
        "score": 0,
        "strengths": [],
        "weaknesses": [],
        "analysis": ""
      },
      "top_strengths": [],
      "priority_improvements": [],
      "recommendation": ""
    }

Structured output is useful because the evaluation can be:

- validated in Lambda
- stored directly in S3
- returned through API Gateway
- rendered by the web interface
- consumed by other systems later

## Scoring

Every category receives a score between 1 and 10.

The overall score is also between 1 and 10.

The overall score should reflect the screenplay across all five evaluation dimensions rather than a single category.

## Model Configuration

The evaluator uses the Amazon Bedrock Converse API.

Default model:

`amazon.nova-lite-v1:0`

The inference configuration uses:

`temperature = 0.2`

A relatively low temperature was chosen because the task is analytical rather than creative.

The goal is to encourage:

- more consistent evaluations
- predictable JSON output
- reduced response variation

The model configuration currently uses:

    inferenceConfig={
        "temperature": 0.2,
        "maxTokens": 6000
    }

## Screenplay Preprocessing

The raw `.fdx` XML is not sent directly to the model.

Before prompting Bedrock, the application converts the screenplay into structured JSON.

The evaluator Lambda then converts the JSON into compact screenplay text.

Example:

    SCENE 1: EXT. FARM - NIGHT

    ACTION: Wheat fields in darkness.

    CHARACTER: HENRY

    DIALOGUE: Was it like this with me?

This preserves screenplay semantics while reducing XML and JSON formatting noise.

## Why Not Send Raw FDX XML?

Raw FDX files can contain:

- XML structure
- formatting information
- outline information
- screenplay content
- metadata

Sending all XML directly to the model would introduce unnecessary tokens and could reduce evaluation quality.

The preprocessing stage therefore keeps only screenplay-relevant information.

## Response Validation

The evaluator Lambda validates the Bedrock response before storing it.

The required top-level fields are:

- overall_score
- summary
- plot_structure_and_pacing
- character_development_and_motivations
- dialogue_and_interactions
- subplots_and_themes
- originality_and_creativity
- top_strengths
- priority_improvements
- recommendation

The local evaluator also validates that scores fall between 1 and 10.

If required fields are missing, the evaluation is rejected rather than silently storing an incomplete response.

## JSON Recovery

The prompt explicitly asks the model not to return Markdown code fences.

However, the implementation includes a defensive JSON parser.

If a model unexpectedly returns:

    ```json
    {
      ...
    }
    ```

the parser attempts to remove the surrounding code fences and recover the JSON object.

This improves resilience without changing the prompt contract.

## Prompt Iteration

The initial design could have simply asked:

    Evaluate this screenplay.

That approach was avoided because it would produce highly variable free-form answers.

The prompt was made more specific by:

1. defining the model role
2. listing the exact evaluation categories
3. describing what each category should consider
4. requiring strengths and weaknesses
5. requiring a numerical score
6. requiring JSON output
7. grounding analysis only in the screenplay
8. using a low temperature

These changes make the output more suitable for an automated application.

## Example Evaluation

A test screenplay produced the following overall result:

`overall_score: 6/10`

Example category scores:

- Plot Structure and Pacing: 7/10
- Character Development and Motivations: 6/10
- Dialogue and Interactions: 5/10
- Subplots and Themes: 6/10
- Originality and Creativity: 7/10

The evaluation also returned:

- screenplay summary
- category strengths
- category weaknesses
- detailed category analysis
- top strengths
- priority improvements
- final recommendation

A complete example result is included in:

`examples/sample_evaluation.json`

## Full Development Prompt

The complete development prompt is stored in:

`prompts/evaluation_prompt.txt`

The deployed evaluator Lambda contains an equivalent prompt structure so the application remains self-contained when packaged through AWS SAM.

## Future Prompt Improvements

Possible future improvements include:

### Few-Shot Examples

Provide examples of strong and weak screenplay evaluations to improve consistency.

### Weighted Scoring

Assign explicit weights to each category when calculating the overall score.

### Genre Awareness

Allow the user to provide screenplay genre so pacing and originality can be evaluated in context.

### Length-Aware Analysis

Adapt the evaluation for:

- short films
- feature films
- television episodes
- pilots

### Separate Evaluation Passes

For very large screenplays, separate Bedrock calls could analyse:

- plot
- characters
- dialogue
- themes

A final model call could combine those results.

### Confidence Scores

The model could provide confidence estimates for individual findings.

## Summary

The prompt engineering approach focuses on:

- explicit evaluation criteria
- screenplay-only grounding
- low-variance inference
- structured JSON output
- defensive response parsing
- compatibility with automated downstream processing

This allows Amazon Bedrock to act as a predictable evaluation component within the wider serverless pipeline.