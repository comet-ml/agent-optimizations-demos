"""
Utility functions for creating the convex evals dataset.
"""

import os

def _walk_answer(answer_dir):
    for dirpath, _, filenames in os.walk(answer_dir):
        if "node_modules" in dirpath or "_generated" in dirpath:
            continue
        for filename in filenames:
            if filename == "package.json" or filename.endswith(".ts"):
                yield os.path.join(dirpath, filename)

def create_convex_dataset_items():
    eval_paths = [
        (category, name, f"evals/{category}/{name}")
        for category in os.listdir("evals")
        if os.path.isdir(f"evals/{category}")
        for name in os.listdir(f"evals/{category}")
        if os.path.isdir(f"evals/{category}/{name}")
    ]
    data = []
    for category, name, eval_path in eval_paths:
        try:
            with open(f"{eval_path}/TASK.txt", "r", encoding="utf-8") as f:
                task_description = f.read()
        except Exception as e:
            print(f"Error reading TASK.txt for {category}/{name}: {e}")
            continue

        answer_paths = list(_walk_answer(f"{eval_path}/answer"))
        answer_paths.sort(key=lambda x: (x.count("/"), x))

        expected = {}
        for file_path in answer_paths:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    base_path = f"{eval_path}/answer"
                    relative_path = os.path.relpath(file_path, base_path)
                    file_content = f.read().strip()
                    expected[relative_path] = file_content
            except UnicodeDecodeError:
                # Skip binary files or files with encoding issues
                print(f"Skipping file with encoding issues: {file_path}")
                continue
            except Exception as e:
                print(f"Error reading file {file_path}: {e}")
                continue

        data.append(
            {
                "input": task_description,
                "expected_output": expected,
                "metadata": {
                    "category": category,
                    "name": name,
                }
            }
        )
    
    return data
