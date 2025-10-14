# Optimizing Json Generation

In this project, we will optimize the prompt that is being used by LangChain to generate JSON outputs. The prompt that we are optimizing can be found [here](https://python.langchain.com/api_reference/_modules/langchain_core/output_parsers/pydantic.html#PydanticOutputParser.get_format_instructions).

The prompt we will be optimizing is used to constrain the output of the generation, as such we will be using the JSONSchemaBench dataset to evaluate the accuracy of the prompt. We will call the LLM with as user message as:

````
{task_description}

The output should be formatted as a JSON instance that conforms to the JSON schema below.

As an example, for the schema {{"properties": {{"foo": {{"title": "Foo", "description": "a list of strings", "type": "array", "items": {{"type": "string"}}}}}}, "required": ["foo"]}} the object {{"foo": ["bar", "baz"]}} is a well-formatted instance of the schema. The object {{"properties": {{"foo": ["bar", "baz"]}}}} is not well-formatted.

Here is the output schema:
```
{json_schema}
```
````
and the task description is: `You need to generate a JSON object that matches the schema below.`

We will run the evaluation and optimization using [`JSONSchemaBench`](https://github.com/guidance-ai/jsonschemabench) which is a dataset
that includes a varied set of real world JSON schemas.

## Code structure

The code is organized as:
1. `optimization`: This folder contains all the Opik specific code
  a. `prompt.py`: The base system prompt that we will optimize.
  b. `evaluation.py`: Script to run an evaluation



## Running Optimizations

Before running the evaluations, you will need to first configure your environment:

```bash
# Install dependencies
uv sync

# Configure opik
opik configure
```

Once the environment is configured, you can run a baseline evaluation using:

```
uv run optimization/evaluation.py
```

and the optimizations using:

```
uv run optimization/optimization.py --optimizer gepa
```

## Results

We have run this optimization task using different models and algorithms:

| Model | Algorithm | Schema Correctness |
|-------|-----------|--------------------|
| gpt-4.1 | Baseline | 0.12 |
| gpt-4.1 | Hierarchical Reflective Optimizer | 0.97 (+708%) |
| gpt-4.1 | Gepa Optimizer | 0.92 (+666%) |

### Hierarchical Reflective Optimizer

The Hierarchical Reflective optimizer improved the schema correctness from 12% of
samples to 97%, a 708% increase.

The new prompt is now:

````
STRICT OUTPUT FORMAT:
- Return only the JSON value that conforms to the schema. Do not include any additional text, explanations, headings, or separators.
- Do not wrap the JSON in Markdown or code fences (no ``` or ```json).
- Do not prepend or append any text (e.g., do not write "Here is the JSON:").
- The response must be a single top-level JSON value exactly as required by the schema (object/array/etc.), with no trailing commas or comments.

The output should be formatted as a JSON instance that conforms to the JSON schema below.

As an example, for the schema {{"properties": {{"foo": {{"title": "Foo", "description": "a list of strings", "type": "array", "items": {{"type": "string"}}}}}}, "required": ["foo"]}} the object {{"foo": ["bar", "baz"]}} is a well-formatted instance of the schema. The object {{"properties": {{"foo": ["bar", "baz"]}}}} is not well-formatted.

Here is the output schema (shown in a code block for readability only — do not include any backticks or Markdown in your output):
```
{json_schema}
```
````

*Last updated: 14th October*
