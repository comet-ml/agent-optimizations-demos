# Agent Optimization - Demos

Opik Agent Optimization is a suite of tools designed to improve prompts and agents, you
can read more about it in the [Opik Agent Optimization documentation](https://www.comet.com/docs/opik/development/optimization-runs/quickstart).

[Opik](https://github.com/comet-ml/opik) is the open-source LLM observability and evaluation platform, built by [Comet](https://www.comet.com). Agent Optimization is its suite for improving prompts and agents against real evaluation data.

In this repository we are going to focus on optimizing real-world prompts and agents
rather than academic benchmarks. The goal is to help you find similar projects to
what you are working on to better understand how Agent Optimization can help.

## Projects

> [!NOTE]
> We are continuously adding new benchmarks, if you have a project you would like us to add just create a Github issue with a link to the project and we will take a look.

Current projects:
1. `Convex evals`: [Convex](https://www.convex.dev/) is an open-source, reactive database that's the best platform for full-stack AI coding. [These evals](https://github.com/get-convex/convex-evals?tab=readme-ov-file) are used to tailor the [Convex AI rules](https://docs.convex.dev/ai/) you can find in their documentation
2. `JSON Schema`: LangChain includes a [prompt](https://python.langchain.com/api_reference/_modules/langchain_core/output_parsers/pydantic.html#PydanticOutputParser.get_format_instructions) to generate JSON outputs that follow a specific schema that can be used for models that don't support tool calls or structured outputs natively. We optimize the prompt using JSON Schema Bench that is a [real world dataset of JSON schemas](https://github.com/guidance-ai/jsonschemabench) 
