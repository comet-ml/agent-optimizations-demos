"""
Optimization script for Next.js evals prompts.

This script uses Opik Optimizer to improve the Next.js coding prompts.
"""

import argparse

import opik
import opik_optimizer
from opik_optimizer import ChatPrompt

from utils.dataset import create_nextjs_dataset_items
from prompt import USER_PROMPT, SYSTEM_PROMPT, CODING_STANDARDS
from agents.nextjs_agent import NextJSAgent
from metrics.metrics import AllNextJSMetrics


def create_metric_function():
    """Create a metric function for optimization."""
    metrics = AllNextJSMetrics(cleanup_on_success=True)
    
    def pass_all_checks(dataset_item: dict, llm_output: str) -> float:
        """Score based on whether all checks pass."""
        results = metrics.score(llm_output)
        
        # Find the overall pass/fail result
        for result in results:
            if result.name == "Overall Pass/Fail":
                return result.value
        
        # Fallback: check if all individual metrics passed
        return 1.0 if all(r.value > 0.0 for r in results) else 0.0
    
    return pass_all_checks


def main():
    """Run the optimization."""
    # Parse command-line arguments
    parser = argparse.ArgumentParser(
        description="Optimize Next.js eval prompts using different optimization algorithms"
    )
    parser.add_argument(
        "--optimizer",
        type=str,
        default="metaprompt",
        choices=["gepa", "evolutionary", "metaprompt", "reflective"],
        help="Optimization algorithm to use (default: metaprompt)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="openai/gpt-4.1",
        help="Model to use for generation (default: openai/gpt-4.1)",
    )
    parser.add_argument(
        "--optimizer-model",
        type=str,
        default="openai/gpt-4.1",
        help="Model to use for optimization reasoning (default: openai/gpt-4.1)",
    )
    parser.add_argument(
        "--max-trials",
        type=int,
        default=10,
        help="Maximum number of optimization trials (default: 10)",
    )
    
    args = parser.parse_args()
    
    # Initialize Opik client
    opik_client = opik.Opik()
    
    # Create or get the dataset
    dataset = opik_client.get_or_create_dataset("nextjs_evals")
    
    # Insert dataset items
    items = create_nextjs_dataset_items()
    print(f"Found {len(items)} evaluation tasks")
    dataset.insert(items)
    
    # Define the prompt to optimize
    prompt = ChatPrompt(
        name="NextJS Coding Standards",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER_PROMPT.format(
                coding_standards=CODING_STANDARDS,
                task="{task}"
            )},
        ],
        model=args.model,
    )
    
    # Create the agent
    agent = NextJSAgent(
        model=args.model,
        project_name="NextJS Evals Optimization",
    )
    
    # Create the metric function
    metric_fn = create_metric_function()
    
    # Select the optimizer
    if args.optimizer == "gepa":
        optimizer = opik_optimizer.GepaOptimizer(
            model=args.optimizer_model,
        )
    elif args.optimizer == "evolutionary":
        optimizer = opik_optimizer.EvolutionaryOptimizer(
            model=args.optimizer_model,
        )
    elif args.optimizer == "metaprompt":
        optimizer = opik_optimizer.MetaPromptOptimizer(
            model=args.optimizer_model,
        )
    elif args.optimizer == "reflective":
        optimizer = opik_optimizer.HierarchicalReflectiveOptimizer(
            model=args.optimizer_model,
        )
    else:
        raise ValueError(f"Invalid optimizer: {args.optimizer}")
    
    print(f"\n🚀 Starting optimization with {args.optimizer} optimizer")
    print(f"   Model: {args.model}")
    print(f"   Optimizer model: {args.optimizer_model}")
    print(f"   Max trials: {args.max_trials}\n")
    
    # Run optimization
    result = optimizer.optimize_prompt(
        prompt=prompt,
        dataset=dataset,
        metric=metric_fn,
        agent=agent,
        max_trials=args.max_trials,
        project_name="NextJS Evals Optimization",
    )
    
    print("\n✅ Optimization complete!")
    print(f"Best score: {result.best_score}")
    print(f"Best prompt:\n{result.best_prompt}")


if __name__ == "__main__":
    main()


