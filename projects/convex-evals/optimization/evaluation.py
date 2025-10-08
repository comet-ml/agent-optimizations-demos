import openai

import opik
from opik.integrations.openai import track_openai

from utils.dataset import create_convex_dataset_items
from prompt import USER_PROMPT, SYSTEM_PROMPT, EXAMPLES, CODING_STANDARDS
from metrics.metrics import create_convex_metrics

# Create a dataset that contains the task description and expected output
opik_client = opik.Opik()
dataset = opik_client.get_or_create_dataset("convex_evals")

dataset.insert(create_convex_dataset_items())

# Define the evaluation task
openai_client = track_openai(openai.OpenAI())

def create_evaluation_task(model_name="gpt-4.1"):
    def _evaluation_task(dataset_item):
        user_prompt = USER_PROMPT.format(
            input=dataset_item["input"],
            examples=EXAMPLES,
            coding_standards=CODING_STANDARDS)

        response = openai_client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        )

        return {"output": response.choices[0].message.content}
    
    return _evaluation_task

# Define the evaluations metrics
evaluation_metrics = create_convex_metrics()

opik.evaluate(
    dataset = dataset,
    task = create_evaluation_task(model_name="gpt-4.1"),
    scoring_metrics = evaluation_metrics,

)
