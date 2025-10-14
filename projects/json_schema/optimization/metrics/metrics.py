"""
Metrics for evaluating JSON schema validation.
"""

import json
from jsonschema import Draft7Validator, FormatChecker, ValidationError, SchemaError
from typing import Any
from opik.evaluation.metrics import base_metric, score_result


class JSONSchemaValidationMetric(base_metric.BaseMetric):
    """Validates that generated JSON output conforms to the provided schema with format checking."""

    def __init__(self, name: str = "JSON Schema Validation"):
        super().__init__(name)
        self.format_checker = FormatChecker()

    def score(self, json_schema: str, llm_output: str, **kwargs: Any) -> score_result.ScoreResult:
        schema = json.loads(json_schema)

        llm_output = llm_output.strip()
        if not llm_output:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason="Empty output - no JSON generated"
            )

        try:
            generated_json = json.loads(llm_output)
        except json.JSONDecodeError as e:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason=f"Invalid JSON - {str(e)}. Output: {llm_output}"
            )

        try:
            validator = Draft7Validator(schema, format_checker=self.format_checker)
            validator.validate(generated_json)

            return score_result.ScoreResult(
                name=self.name,
                value=1.0,
                reason="Valid JSON conforming to schema"
            )
        except ValidationError as e:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason=f"Schema validation failed: {e.message}"
            )
        except SchemaError as e:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason=f"Invalid schema: {e.message}"
            )


def create_json_schema_metrics():
    """Create all JSON schema evaluation metrics.

    Returns a list containing the JSON schema validation metric.
    """
    return JSONSchemaValidationMetric()
