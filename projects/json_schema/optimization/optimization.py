import argparse
import opik
import opik_optimizer
from opik_optimizer import ChatPrompt
from prompt import JSON_SCHEMA_FORMAT_INSTRUCTIONS
from metrics.metrics import JSONSchemaValidationMetric

# Define the prompt to optimize
prompt = ChatPrompt(
    name="JSON Schema Generation",
    messages=[
        {
            "role": "user",
            "content": JSON_SCHEMA_FORMAT_INSTRUCTIONS
        }
    ],
    model="gpt-4.1"
)

# Define the dataset to optimize the prompt on
opik_client = opik.Opik()
dataset = opik_client.get_or_create_dataset("json_schema_evals")

# Define the optimization metric
def json_schema_validation(dataset_item, llm_output):
    metric = JSONSchemaValidationMetric()
    return metric.score(json_schema=dataset_item["json_schema"], llm_output=llm_output)

if __name__ == "__main__":
    # Parse command-line arguments
    parser = argparse.ArgumentParser(description='Optimize prompts using different optimization algorithms')
    parser.add_argument('--optimizer', type=str, default='gepa',
                        choices=['gepa', 'evolutionary', 'metaprompt', 'reflective'],
                        help='Optimization algorithm to use (default: gepa)')

    args = parser.parse_args()

    if args.optimizer == 'gepa':
        optimizer = opik_optimizer.GepaOptimizer(
            model="gpt-4.1",
            reflection_model="openai/gpt-5"
        )
    elif args.optimizer == 'evolutionary':
        optimizer = opik_optimizer.EvolutionaryOptimizer(
            model="gpt-4.1",
            reasoning_model="openai/gpt-5"
        )
    elif args.optimizer == 'metaprompt':
        optimizer = opik_optimizer.MetaPromptOptimizer(
            reasoning_model="openai/gpt-5"
        )
    elif args.optimizer == 'reflective':
        optimizer = opik_optimizer.HierarchicalReflectiveOptimizer(
            reasoning_model="openai/gpt-5"
        )
    else:
        raise ValueError(f"Invalid optimizer: {args.optimizer}")

    optimizer.optimize_prompt(
        prompt=prompt,
        dataset=dataset,
        metric=json_schema_validation,
    )

