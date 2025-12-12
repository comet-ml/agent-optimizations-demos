"""
Next.js Agent for code generation.

This agent handles:
1. Reading task prompts and input files
2. Calling the LLM to generate code changes
3. Applying changes to a temp directory
4. Returning the temp directory path for metrics to validate
"""

import json
import os
import re
import shutil
import uuid
from pathlib import Path
from typing import Any

import litellm
import opik
from opik import opik_context
from opik.integrations.litellm import track_completion

from opik_optimizer import ChatPrompt, OptimizableAgent

from utils.dataset import get_task_prompt, get_task_input_dir


def get_experiments_dir() -> Path:
    """Get the experiments directory path."""
    # Go up from agents/ to optimization/ to next-evals/
    current_dir = Path(__file__).parent
    experiments_dir = current_dir.parent.parent / "experiments"
    experiments_dir.mkdir(parents=True, exist_ok=True)
    return experiments_dir


tracked_completion = track_completion()(litellm.completion)


# System prompt for generating file changes (matches next-evals-oss format)
FULL_FILE_SYSTEM_PROMPT = """
Please provide your changes as complete file contents. Use this format for each file you need to modify, create, or delete:

```file=path/to/file.tsx action=replace
complete file content here
```

For example:
```file=app/Component.tsx action=replace
export default function Component() {
  const new = "code";
  return <div>{new}</div>;
}
```

```file=app/NewComponent.tsx action=add
export default function NewComponent() {
  return <div>New component</div>;
}
```

```file=app/OldComponent.tsx action=delete
```

Rules:
- Always specify an action: add, replace, or delete
- For add/replace: provide the complete file content, not partial changes
- For delete: you can leave the content empty or omit it
- Use the exact file path relative to the project root
- Maintain proper indentation and formatting
- Include all imports and exports that the file needs
- Do not modify *.test.tsx files
"""


def copy_folder(source: Path, destination: Path, exclude_test_files: bool = False) -> None:
    """Copy a folder recursively, optionally excluding test files."""
    if not destination.exists():
        destination.mkdir(parents=True, exist_ok=True)
    
    for entry in source.iterdir():
        # Skip node_modules
        if entry.name == "node_modules":
            continue
        
        # Skip test files if requested
        if exclude_test_files and (
            entry.name.endswith(".test.tsx") or entry.name.endswith(".test.ts")
        ):
            continue
        
        dest_path = destination / entry.name
        
        if entry.is_dir():
            copy_folder(entry, dest_path, exclude_test_files)
        elif entry.is_file():
            shutil.copy2(entry, dest_path)


@opik.track
def copy_test_files(source: Path, destination: Path) -> None:
    """Copy only test files from source to destination."""
    for entry in source.iterdir():
        if entry.name == "node_modules":
            continue
        
        dest_path = destination / entry.name
        
        if entry.is_dir():
            copy_test_files(entry, dest_path)
        elif entry.is_file() and (
            entry.name.endswith(".test.tsx") or entry.name.endswith(".test.ts")
        ):
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(entry, dest_path)


def read_project_files(directory: Path) -> str:
    """Read all project files and return as formatted string."""
    ignore_patterns = [
        ".git", ".next", "node_modules", ".gitignore", ".DS_Store",
        "*.log", "README.md", "build", "pnpm-lock.yaml", "*.test.tsx", "*.test.ts"
    ]
    
    all_files = []
    
    def should_ignore(name: str) -> bool:
        for pattern in ignore_patterns:
            if pattern.startswith("*"):
                if name.endswith(pattern[1:]):
                    return True
            elif pattern == name:
                return True
        return False
    
    def process_directory(current_dir: Path, relative_path: str = ""):
        for entry in sorted(current_dir.iterdir()):
            entry_relative = os.path.join(relative_path, entry.name) if relative_path else entry.name
            
            if should_ignore(entry.name):
                continue
            
            if entry.is_dir():
                process_directory(entry, entry_relative)
            elif entry.is_file():
                try:
                    content = entry.read_text(encoding="utf-8")
                    all_files.append(f"""
File: {entry_relative}
```
{content}
```
""")
                except Exception:
                    pass
    
    process_directory(directory)
    return "\n".join(all_files)


@opik.track
def parse_file_blocks(llm_output: str) -> list[dict]:
    """Parse LLM output to extract file blocks."""
    file_blocks = []
    regex = r'```file=([^\s]+)(?:\s+action=(add|replace|delete))?\n([\s\S]*?)```'
    
    for match in re.finditer(regex, llm_output):
        file_path = match.group(1).strip()
        action = match.group(2) or "replace"
        content = match.group(3) or ""
        
        # Skip test files
        if file_path.endswith(".test.tsx") or file_path.endswith(".test.ts"):
            continue
        
        file_blocks.append({
            "file_path": file_path,
            "action": action,
            "content": content,
        })
    
    return file_blocks


@opik.track
def apply_file_blocks(file_blocks: list[dict], target_dir: Path) -> None:
    """Apply file blocks to the target directory."""
    for block in file_blocks:
        file_path = target_dir / block["file_path"]
        action = block["action"]
        content = block["content"]
        
        if action == "delete":
            if file_path.exists():
                if file_path.is_dir():
                    shutil.rmtree(file_path)
                else:
                    file_path.unlink()
        else:  # add or replace
            # If a directory exists at this path, remove it first
            if file_path.exists() and file_path.is_dir():
                shutil.rmtree(file_path)
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content, encoding="utf-8")


class NextJSAgent(OptimizableAgent):
    """
    Next.js code generation agent.
    
    This agent:
    1. Reads task data from the next-evals-oss evals directory
    2. Calls the LLM to generate code changes
    3. Applies changes to a temp directory
    4. Returns the temp directory path for metrics to validate
    
    Args:
        model: LiteLLM model name for LLM calls
        model_parameters: Additional parameters for LLM calls
        keep_temp_dir: If True, don't mark temp dir for auto-cleanup
    """
    
    def __init__(
        self,
        model: str = "openai/gpt-4.1",
        model_parameters: dict[str, Any] | None = None,
        keep_temp_dir: bool = True,
        project_name: str = "NextJS Evals",
    ):
        super().__init__()
        self.model = model
        self.model_parameters = model_parameters or {}
        self.keep_temp_dir = keep_temp_dir
        self.project_name = project_name
    
    @opik.track(name="nextjs_agent_invocation")
    def invoke_agent(
        self,
        prompts: dict[str, ChatPrompt],
        dataset_item: dict[str, Any],
        seed: int | None = None,
        allow_tool_use: bool = True,
    ) -> str:
        """
        Execute the Next.js code generation pipeline.
        
        Args:
            prompts: Dict of ChatPrompt objects (uses 'main' prompt)
            dataset_item: Dataset item containing 'task_name'
            seed: Optional random seed (unused)
            allow_tool_use: Whether to allow tool use (unused)
        
        Returns:
            JSON string with {"output_dir": "/tmp/xxx", "task_name": "...", "raw_output": "..."}
        """
        task_name = dataset_item["task_name"]
        
        # Get the main prompt (or first available)
        main_prompt = prompts.get("main") or next(iter(prompts.values()))
        
        # Load task data
        task_prompt = get_task_prompt(task_name)
        input_dir = get_task_input_dir(task_name)
        
        # Create experiment directory with unique ID
        experiment_id = str(uuid.uuid4())[:8]
        experiments_dir = get_experiments_dir()
        output_dir = experiments_dir / f"{task_name}_{experiment_id}"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        copy_folder(input_dir, output_dir, exclude_test_files=True)
        
        # Read project files from the temp directory
        file_contents = read_project_files(output_dir)
        
        # Build the full user prompt
        user_prompt_content = f"""
I'll provide the full content of a Next.js project. You are not allowed to modify any *.test.tsx files. Here are all the files in the project:

{file_contents}

Your task is to {task_prompt}.
"""
        
        # Get messages from the main prompt with task context
        messages = main_prompt.get_messages({"task": task_prompt, "files": file_contents})
        
        # Override user message with our constructed prompt
        messages = [
            {"role": "system", "content": FULL_FILE_SYSTEM_PROMPT + "\n\n" + (main_prompt.system or "")},
            {"role": "user", "content": user_prompt_content},
        ]
        
        # Call the LLM
        response = tracked_completion(
            model=self.model,
            messages=messages,
            metadata={
                "opik": {
                    "current_span_data": opik_context.get_current_span_data(),
                    "tags": ["nextjs-eval", task_name],
                },
            },
            **self.model_parameters,
        )
        
        raw_output = response.choices[0].message.content
        
        # Parse and apply file changes
        file_blocks = parse_file_blocks(raw_output)
        apply_file_blocks(file_blocks, output_dir)
        
        # Copy test files back after applying changes
        copy_test_files(input_dir, output_dir)
        
        # Return the result as JSON
        result = {
            "output_dir": str(output_dir),
            "task_name": task_name,
            "model": self.model,
            "experiment_id": experiment_id,
            "raw_output": raw_output,
            "files_modified": len(file_blocks),
        }
        
        return json.dumps(result)

