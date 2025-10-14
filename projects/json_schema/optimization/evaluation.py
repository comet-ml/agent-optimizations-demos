import json
import opik
from opik.evaluation.models import LiteLLMChatModel
from utils.dataset import create_json_schema_dataset_items
from prompt import (
    JSON_SCHEMA_FORMAT_INSTRUCTIONS
)
from metrics.metrics import create_json_schema_metrics

MODEL_NAME = "gpt-4.1"

# Create a dataset that contains the JSON schemas from HuggingFace
opik_client = opik.Opik()
dataset = opik_client.get_or_create_dataset("json_schema_evals")

dataset.insert(create_json_schema_dataset_items())

def create_evaluation_task(model_name="gpt-4.1"):
    def evaluation_task(dataset_item):
        model = LiteLLMChatModel(model_name=model_name)

        response = model.generate_provider_response(
            messages=[
                {
                    "role": "user",
                    "content": JSON_SCHEMA_FORMAT_INSTRUCTIONS.format(
                        task_description=dataset_item["task_description"],
                        json_schema=dataset_item["json_schema"])
                }
            ]
        )

        return {"llm_output": response.choices[0].message.content}

    return evaluation_task


# Define the evaluations metrics
evaluation_metrics = create_json_schema_metrics()

opik.evaluate(
    dataset=dataset,
    task=create_evaluation_task(model_name=MODEL_NAME),
    scoring_metrics=[evaluation_metrics],
    experiment_config={
        "prompt": JSON_SCHEMA_FORMAT_INSTRUCTIONS,
        "model": MODEL_NAME
    }
)
