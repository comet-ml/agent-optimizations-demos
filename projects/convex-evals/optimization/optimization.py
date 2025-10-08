import argparse
import opik
import opik_optimizer
from opik_optimizer import ChatPrompt
from prompt import USER_PROMPT, SYSTEM_PROMPT, EXAMPLES, CODING_STANDARDS
from metrics.metrics import ConvexTypecheckMetric

# Define the prompt to optimize
prompt = ChatPrompt(
    name="Convex AI rules",
    messages=[
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": USER_PROMPT.format(
                    examples=EXAMPLES,
                    coding_standards=CODING_STANDARDS,
                    input="{input}"
                 )
        }
    ],
    model="gpt-4.1"
)

# Define the dataset to optimize the prompt on
opik_client = opik.Opik()
dataset = opik_client.get_or_create_dataset("convex_evals")

# Define the optimization metric
def pass_typecheck(dataset_item, llm_output):
    metric = ConvexTypecheckMetric()
    return metric.score(dataset_item["input"], llm_output, dataset_item["expected_output"])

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
            reasoning_model="openai/gpt-5"
        )
    elif args.optimizer == 'metaprompt':
        optimizer = opik_optimizer.MetaPromptOptimizer(
            reasoning_model="openai/gpt-5"
        )
    elif args.optimizer == 'reflective':
        optimizer = opik_optimizer.ReflectiveOptimizer(
            reasoning_model="openai/gpt-5"
        )
    else:
        raise ValueError(f"Invalid optimizer: {args.optimizer}")

    optimizer.optimize_prompt(
        prompt=prompt,
        dataset=dataset,
        metric=pass_typecheck,
    )
