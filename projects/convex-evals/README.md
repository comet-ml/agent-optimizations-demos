# Optimizing Convex Evals

This is a fork / update of the Convex Evals repository that you can find [here](https://github.com/get-convex/convex-evals).

In order to optimize the prompts, we have refactored the code to be a little simpler to read and
manipulate.

## Code structure

The code is organized as:
1. `evals`: This folder contains a list of evaluation tasks. There are around 65 evaluations split by category. For each task, we have `task.txt` file that includes the user prompt and the `answer` folder contains the code files to generate that we can use as baseline.
2. `examples`: This folder contains an end to end chat app example that is used as part of the prompt
3. `optimization`: This folder contains all the Opik specific code
    a. `prompt.py`: The base system prompt that we will optimize. This prompt is around ~10k tokens.
    b. `evaluation.py`: Script to run an evaluation
    c. `metrics/metrics.py`: The metrics we are going to be evaluating the prompt on, includes:
        i. `ConvexInstallMetric`: Checks that `bun install` succeeds
        ii. `ConvexCodegenMetric`: Checks that `convex codegen` succeeds
        iii. `ConvexTypecheckMetric`: Checks that it passes `tsc` type checking
        iv. `ConvexESLintMetric`: Checks that eslint checks pass
    d. `optimization.py`: Runs optimization algorithms to improve the prompt

> [!NOTE]
> There are two metrics that are part of the Convex Evals repository (`ConvexDeployMetric` and `ConvexTestsMetric`) that have not yet been ported. We will add these soon.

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
uv run optimization/optimization.py --optimizer reflective
```

*Last updated: 8th October*
