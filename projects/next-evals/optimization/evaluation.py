"""
Evaluation script for Next.js evals.

This script runs a baseline evaluation of the prompts against the Next.js evals dataset.
"""

import argparse

import opik
from opik_optimizer import ChatPrompt

from utils.dataset import create_nextjs_dataset_items
from prompt import USER_PROMPT, SYSTEM_PROMPT, CODING_STANDARDS
from agents.nextjs_agent import NextJSAgent
from metrics.metrics import AllNextJSMetrics, LLMDurationMetric


def create_evaluation_task(model_name: str = "openai/gpt-4.1"):
    """Create an evaluation task that uses the NextJSAgent."""
    
    agent = NextJSAgent(model=model_name)
    
    # Create the prompt
    prompt = ChatPrompt(
        name="NextJS Eval Prompt",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER_PROMPT.format(
                coding_standards=CODING_STANDARDS,
                task="{task}"
            )},
        ],
        model=model_name,
    )
    
    @opik.track(name="nextjs_eval_task")
    def _evaluation_task(dataset_item: dict) -> dict:
        """Run a single evaluation."""
        # The agent expects prompts as a dict
        prompts = {"main": prompt}
        
        # Run the agent
        output = agent.invoke_agent(
            prompts=prompts,
            dataset_item=dataset_item,
        )
        
        return {"output": output}
    
    return _evaluation_task


def main():
    """Run the evaluation."""
    # Parse command-line arguments
    parser = argparse.ArgumentParser(
        description="Run Next.js evals baseline evaluation"
    )
    parser.add_argument(
        "--model",
        type=str,
        default="openai/gpt-4.1",
        help="Model to use for generation (default: openai/gpt-4.1)",
    )
    parser.add_argument(
        "--cleanup",
        action="store_true",
        default=True,
        help="Clean up experiment directories on success (default: True)",
    )
    parser.add_argument(
        "--no-cleanup",
        action="store_false",
        dest="cleanup",
        help="Keep experiment directories after evaluation",
    )
    
    args = parser.parse_args()
    
    # Initialize Opik client
    opik_client = opik.Opik()
    
    # Create or get the dataset
    dataset = opik_client.get_or_create_dataset("nextjs_evals")
    
    # Insert dataset items
    items = create_nextjs_dataset_items()
    print(f"Found {len(items)} evaluation tasks")
    print(f"Model: {args.model}")
    print(f"Cleanup on success: {args.cleanup}")
    
    dataset.insert(items)
    
    # Create the evaluation metrics
    evaluation_metrics = [
        AllNextJSMetrics(cleanup_on_success=args.cleanup),
        LLMDurationMetric(),
    ]
    
    # Experiment config with model info
    experiment_config = {
        "model": args.model,
        "prompt_version": "v1",
        "cleanup_on_success": args.cleanup,
    }
    
    # Run the evaluation
    # Format model name for experiment (replace slashes with underscores)
    model_suffix = args.model.replace("/", "_")
    experiment_name = f"nextjs_evals_{model_suffix}"
    
    opik.evaluate(
        dataset=dataset,
        task=create_evaluation_task(model_name=args.model),
        scoring_metrics=evaluation_metrics,
        experiment_config=experiment_config,
        experiment_name=experiment_name,
    )


if __name__ == "__main__":
    main()

