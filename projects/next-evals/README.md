# Optimizing Next.js Evals

This project integrates the [next-evals-oss](https://github.com/vercel/next-evals-oss) repository as a submodule and provides an Opik-based optimization framework for improving Next.js code generation prompts.

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  Opik Dataset   │────▶│   NextJSAgent   │────▶│     Metrics     │
│  (task names)   │     │  (code gen)     │     │ (build/lint/test)│
└─────────────────┘     └─────────────────┘     └─────────────────┘
         │                      │                        │
         │                      ▼                        │
         │              ┌─────────────────┐              │
         └─────────────▶│    Optimizer    │◀─────────────┘
                        │  (prompt tuning) │
                        └─────────────────┘
```

### Flow

1. **Dataset**: Contains lightweight task identifiers (e.g., `{"task_name": "001-server-component"}`)
2. **Agent**: Loads task data, calls LLM, applies code changes to temp directory
3. **Metrics**: Validates the generated code (build, lint, test)
4. **Optimizer**: Uses feedback to improve the prompts

## Code Structure

```
projects/next-evals/
├── next-evals-oss/          # Git submodule with 50+ Next.js evals
├── optimization/
│   ├── prompt.py            # Next.js 15 coding standards (~10k tokens)
│   ├── evaluation.py        # Baseline evaluation script
│   ├── optimization.py      # Prompt optimization script
│   ├── agents/
│   │   └── nextjs_agent.py  # OptimizableAgent implementation
│   ├── metrics/
│   │   └── metrics.py       # Build, lint, test validation
│   └── utils/
│       └── dataset.py       # Task name extraction
├── pyproject.toml
└── README.md
```

## Setup

### Prerequisites

- Python 3.12+
- Node.js 18+ with pnpm
- uv (Python package manager)

### Installation

```bash
# Navigate to the project
cd projects/next-evals

# Initialize the submodule
git submodule update --init --recursive

# Install Python dependencies
uv sync

# Install shared Node.js dependencies (for the evals)
cd next-evals-oss/evals && pnpm install && cd ../..

# Configure Opik
opik configure
```

## Running Evaluations

### Baseline Evaluation

Run a baseline evaluation to measure current prompt performance:

```bash
uv run optimization/evaluation.py
```

### Prompt Optimization

Optimize the prompts using different algorithms:

```bash
# MetaPrompt optimizer (default)
uv run optimization/optimization.py --optimizer metaprompt

# Evolutionary optimizer
uv run optimization/optimization.py --optimizer evolutionary

# GEPA optimizer
uv run optimization/optimization.py --optimizer gepa

# Hierarchical Reflective optimizer
uv run optimization/optimization.py --optimizer reflective
```

### Options

```bash
uv run optimization/optimization.py --help

Options:
  --optimizer {gepa,evolutionary,metaprompt,reflective}
                        Optimization algorithm to use (default: metaprompt)
  --model MODEL         Model for generation (default: openai/gpt-4.1)
  --optimizer-model MODEL
                        Model for optimization reasoning (default: openai/gpt-4.1)
  --max-trials N        Maximum optimization trials (default: 10)
```

## Metrics

The evaluation uses four metrics:

| Metric | Description |
|--------|-------------|
| `pnpm install` | Shared dependencies are available |
| `next build` | Project builds successfully |
| `next lint` | No ESLint errors |
| `vitest run` | All tests pass |

All metrics must pass for an eval to be considered successful.

## Next.js Evals

The `next-evals-oss` submodule contains 50+ evaluation tasks covering:

- Server Components vs Client Components
- Data fetching patterns
- Routing (dynamic routes, parallel routes, intercepting routes)
- Metadata API
- Server Actions
- Route Handlers
- Cookies and Headers
- Search Params
- Images and Fonts
- AI SDK integration
- And more...

Each eval has:
- `input/` - The starting Next.js project with failing tests
- `prompt.md` - The task description
- Tests that validate the solution

## Differences from Convex-Evals

| Aspect | Convex-Evals | Next-Evals |
|--------|--------------|------------|
| Dataset | Full code + expected output | Just task names |
| Execution | Metrics run validation | Agent generates, Metrics validate |
| Pattern | Custom metrics | OptimizableAgent + Metrics |
| Task format | `TASK.txt` + `answer/` | `prompt.md` + `input/` |

## License

MIT


