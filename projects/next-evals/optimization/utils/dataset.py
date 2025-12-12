"""
Utility functions for creating the Next.js evals dataset.

This module provides lightweight dataset creation that only tracks task names,
allowing the agent to load full task data when needed.
"""

import os
from pathlib import Path
import opik

def get_evals_directory() -> Path:
    """Get the path to the next-evals-oss/evals directory."""
    # Go up from utils/ to optimization/ to next-evals/ then into next-evals-oss/evals/
    current_dir = Path(__file__).parent
    evals_dir = current_dir.parent.parent / "next-evals-oss" / "evals"
    return evals_dir


def create_nextjs_dataset_items() -> list[dict]:
    """
    Create dataset items containing only task names.
    
    Returns a list of dictionaries with:
    - task_name: The eval directory name (e.g., "001-server-component")
    
    The full task data (prompt.md, input/ files) will be loaded by the agent
    at runtime.
    """
    evals_dir = get_evals_directory()
    
    if not evals_dir.exists():
        raise FileNotFoundError(
            f"Evals directory not found at {evals_dir}. "
            "Make sure the next-evals-oss submodule is initialized."
        )
    
    data = []
    
    # List all eval directories (they start with numbers like 000-, 001-, etc.)
    for entry in sorted(os.listdir(evals_dir)):
        eval_path = evals_dir / entry
        
        # Skip non-directories and special files
        if not eval_path.is_dir():
            continue
        
        # Skip directories that don't look like evals (should have prompt.md)
        prompt_path = eval_path / "prompt.md"
        if not prompt_path.exists():
            continue
        
        # Skip directories without input/ folder
        input_path = eval_path / "input"
        if not input_path.exists():
            continue
        
        data.append({
            "task_name": entry,
        })
    
    return data

@opik.track
def get_task_prompt(task_name: str) -> str:
    """
    Load the prompt.md content for a specific task.
    
    Args:
        task_name: The eval directory name (e.g., "001-server-component")
    
    Returns:
        The content of prompt.md
    """
    evals_dir = get_evals_directory()
    prompt_path = evals_dir / task_name / "prompt.md"
    
    if not prompt_path.exists():
        raise FileNotFoundError(f"prompt.md not found for task {task_name}")
    
    return prompt_path.read_text(encoding="utf-8")

@opik.track
def get_task_input_dir(task_name: str) -> Path:
    """
    Get the path to the input/ directory for a specific task.
    
    Args:
        task_name: The eval directory name (e.g., "001-server-component")
    
    Returns:
        Path to the input/ directory
    """
    evals_dir = get_evals_directory()
    input_path = evals_dir / task_name / "input"
    
    if not input_path.exists():
        raise FileNotFoundError(f"input/ directory not found for task {task_name}")
    
    return input_path

