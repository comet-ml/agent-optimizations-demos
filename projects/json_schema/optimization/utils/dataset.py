"""
Utility functions for creating the json_schema evals dataset.
"""

from datasets import load_dataset

def create_json_schema_dataset_items(nb_samples: int = 100):
    """
    Load the JSONSchemaBench dataset from HuggingFace and transform it
    into the format expected by Opik evaluations.

    Returns:
        list: Dataset items with input (json_schema), expected_output, and metadata
    """
    # Load the dataset from HuggingFace
    dataset = load_dataset("epfl-dlab/JSONSchemaBench")

    data = []

    # Process all splits and subsets
    for split_name, split_data in dataset.items():
        for item in split_data:
            data.append({
                "task_description": "You need to generate a JSON object that matches the schema below.",
                "json_schema": item["json_schema"],
                "metadata": {
                    "unique_id": item["unique_id"],
                    "subset": split_name,
                }
            })
        
            if len(data) >= nb_samples:
                break
        
        if len(data) >= nb_samples:
                break

    return data
