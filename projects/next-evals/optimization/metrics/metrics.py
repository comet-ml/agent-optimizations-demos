"""
Next.js evaluation metrics.

These metrics validate the generated code by running:
- pnpm install
- next build
- next lint
- vitest run

The agent returns a temp directory path, and metrics run validation on it.
"""

import json
import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import opik
from opik.evaluation.metrics import base_metric, score_result
from opik.message_processing.emulation.models import SpanModel


def _setup_experiment_dir(output_dir: str | Path) -> tuple[bool, str]:
    """
    Set up an experiment directory with proper node_modules.
    
    Runs pnpm install in the experiment directory to ensure all
    dependencies are available for next build, vitest, etc.
    
    Args:
        output_dir: Path to the experiment directory
        
    Returns:
        Tuple of (success, message)
    """
    output_path = Path(output_dir)
    experiment_node_modules = output_path / "node_modules"
    
    # Remove any existing broken/partial node_modules
    if experiment_node_modules.exists():
        if experiment_node_modules.is_symlink():
            experiment_node_modules.unlink()
        else:
            # Check if it looks complete (has .bin with next)
            next_bin = experiment_node_modules / ".bin" / "next"
            if next_bin.exists():
                return True, "Dependencies already installed"
            # Partial install, remove it
            shutil.rmtree(experiment_node_modules)
    
    # Run pnpm install in the experiment directory
    try:
        result = subprocess.run(
            ["pnpm", "install", "--prefer-offline"],
            cwd=str(output_path),
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            return False, f"pnpm install failed: {result.stderr[-500:]}"
        return True, "Dependencies installed successfully"
    except Exception as e:
        return False, f"pnpm install error: {str(e)}"


def _parse_agent_output(output: str) -> dict:
    """Parse the JSON output from the agent."""
    try:
        return json.loads(output)
    except json.JSONDecodeError:
        return {"error": "Failed to parse agent output as JSON", "raw": output}


# Standalone functions for metric execution

def _run_install_check(output_dir: str) -> score_result.ScoreResult:
    """Run pnpm install check with opik tracking."""
    if not output_dir or not Path(output_dir).exists():
        return score_result.ScoreResult(
            name="pnpm install succeeds",
            value=0.0,
            reason=f"Output directory not found: {output_dir}"
        )
    
    # Set up the experiment directory with node_modules
    success, message = _setup_experiment_dir(output_dir)
    
    if not success:
        return score_result.ScoreResult(
            name="pnpm install succeeds",
            value=0.0,
            reason=message
        )
    
    return score_result.ScoreResult(
        name="pnpm install succeeds",
        value=1.0,
        reason=f"Dependencies ready: {message}"
    )


def _run_build_check(output_dir: str) -> score_result.ScoreResult:
    """Run next build check."""
    if not output_dir or not Path(output_dir).exists():
        return score_result.ScoreResult(
            name="next build succeeds",
            value=0.0,
            reason=f"Output directory not found: {output_dir}"
        )
    
    try:
        # Use pnpm to run next build (uses local node_modules)
        result = subprocess.run(
            ["pnpm", "build-only"],
            cwd=output_dir,
            capture_output=True,
            text=True,
            env={**os.environ, "NEXT_TELEMETRY_DISABLED": "1"},
        )
        
        if result.returncode != 0:
            error_output = result.stdout + "\n" + result.stderr
            return score_result.ScoreResult(
                name="next build succeeds",
                value=0.0,
                reason=f"Build failed: {error_output[-1000:]}"  # Last 1000 chars
            )
        
        return score_result.ScoreResult(
            name="next build succeeds",
            value=1.0,
            reason="Build succeeded"
        )
        
    except Exception as e:
        return score_result.ScoreResult(
            name="next build succeeds",
            value=0.0,
            reason=f"Build error: {str(e)}"
        )


def _run_lint_check(output_dir: str) -> score_result.ScoreResult:
    """Run next lint check."""
    if not output_dir or not Path(output_dir).exists():
        return score_result.ScoreResult(
            name="next lint succeeds",
            value=0.0,
            reason=f"Output directory not found: {output_dir}"
        )
    
    try:
        # Ensure eslint config exists
        eslint_config = Path(output_dir) / ".eslintrc.json"
        if not eslint_config.exists():
            eslint_config.write_text('{"extends": "next/core-web-vitals"}')
        
        # Use pnpm to run next lint (uses local node_modules)
        result = subprocess.run(
            ["pnpm", "lint"],
            cwd=output_dir,
            capture_output=True,
            text=True,
        )
        
        if result.returncode != 0:
            error_output = result.stdout + "\n" + result.stderr
            return score_result.ScoreResult(
                name="next lint succeeds",
                value=0.0,
                reason=f"Lint failed: {error_output[-1000:]}"
            )
        
        return score_result.ScoreResult(
            name="next lint succeeds",
            value=1.0,
            reason="Lint passed"
        )
        
    except Exception as e:
        return score_result.ScoreResult(
            name="next lint succeeds",
            value=0.0,
            reason=f"Lint error: {str(e)}"
        )


def _run_test_check(output_dir: str) -> score_result.ScoreResult:
    """Run vitest tests check."""
    if not output_dir or not Path(output_dir).exists():
        return score_result.ScoreResult(
            name="vitest tests pass",
            value=0.0,
            reason=f"Output directory not found: {output_dir}"
        )
    
    try:
        # Use pnpm to run vitest (uses local node_modules)
        result = subprocess.run(
            ["pnpm", "test", "run"],
            cwd=output_dir,
            capture_output=True,
            text=True,
        )
        
        if result.returncode != 0:
            error_output = result.stdout + "\n" + result.stderr
            return score_result.ScoreResult(
                name="vitest tests pass",
                value=0.0,
                reason=f"Tests failed: {error_output[-1000:]}"
            )
        
        return score_result.ScoreResult(
            name="vitest tests pass",
            value=1.0,
            reason="Tests passed"
        )
        
    except Exception as e:
        return score_result.ScoreResult(
            name="vitest tests pass",
            value=0.0,
            reason=f"Test error: {str(e)}"
        )


class NextJSInstallMetric(base_metric.BaseMetric):
    """Metric: pnpm install succeeds in experiment directory."""
    
    def __init__(self, name: str = "pnpm install succeeds"):
        super().__init__(name)
    
    def score(
        self,
        output: str,
        **kwargs: Any,
    ) -> score_result.ScoreResult:
        """Score based on whether dependencies are set up correctly."""
        parsed = _parse_agent_output(output)
        
        if "error" in parsed:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason=f"Agent error: {parsed.get('error', 'Unknown error')}"
            )
        
        output_dir = parsed.get("output_dir")
        return _run_install_check(output_dir)


class NextJSBuildMetric(base_metric.BaseMetric):
    """Metric: next build succeeds."""
    
    def __init__(self, name: str = "next build succeeds"):
        super().__init__(name)
    
    def score(
        self,
        output: str,
        **kwargs: Any,
    ) -> score_result.ScoreResult:
        """Score based on whether next build succeeds."""
        parsed = _parse_agent_output(output)
        
        if "error" in parsed:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason=f"Agent error: {parsed.get('error', 'Unknown error')}"
            )
        
        output_dir = parsed.get("output_dir")
        return _run_build_check(output_dir)


class NextJSLintMetric(base_metric.BaseMetric):
    """Metric: next lint succeeds."""
    
    def __init__(self, name: str = "next lint succeeds"):
        super().__init__(name)
    
    def score(
        self,
        output: str,
        **kwargs: Any,
    ) -> score_result.ScoreResult:
        """Score based on whether next lint succeeds."""
        parsed = _parse_agent_output(output)
        
        if "error" in parsed:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason=f"Agent error: {parsed.get('error', 'Unknown error')}"
            )
        
        output_dir = parsed.get("output_dir")
        return _run_lint_check(output_dir)


class NextJSTestMetric(base_metric.BaseMetric):
    """Metric: vitest tests pass."""
    
    def __init__(self, name: str = "vitest tests pass"):
        super().__init__(name)
    
    def score(
        self,
        output: str,
        **kwargs: Any,
    ) -> score_result.ScoreResult:
        """Score based on whether vitest tests pass."""
        parsed = _parse_agent_output(output)
        
        if "error" in parsed:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason=f"Agent error: {parsed.get('error', 'Unknown error')}"
            )
        
        output_dir = parsed.get("output_dir")
        return _run_test_check(output_dir)


class AllNextJSMetrics(base_metric.BaseMetric):
    """Comprehensive Next.js evaluation metric that runs all checks.
    
    Runs install first, then build/lint/test in parallel for faster execution.
    """
    
    def __init__(
        self,
        name: str = "Next.js Comprehensive Evaluation",
        cleanup_on_success: bool = True,
    ):
        super().__init__(name)
        self.cleanup_on_success = cleanup_on_success
    
    def score(
        self,
        output: str,
        **kwargs: Any,
    ) -> list[score_result.ScoreResult]:
        """Run all Next.js evaluation checks and return array of ScoreResult objects.
        
        Executes install first, then runs build, lint, and test in parallel.
        """
        parsed = _parse_agent_output(output)
        
        # Handle agent errors
        if "error" in parsed:
            error_reason = f"Agent error: {parsed.get('error', 'Unknown error')}"
            return [
                score_result.ScoreResult(name="pnpm install succeeds", value=0.0, reason=error_reason),
                score_result.ScoreResult(name="next build succeeds", value=0.0, reason=error_reason),
                score_result.ScoreResult(name="next lint succeeds", value=0.0, reason=error_reason),
                score_result.ScoreResult(name="vitest tests pass", value=0.0, reason=error_reason),
                score_result.ScoreResult(name="Overall Pass/Fail", value=0.0, reason="❌ Agent error"),
            ]
        
        output_dir = parsed.get("output_dir")
        
        # Run install first (required before other checks)
        install_result = _run_install_check(output_dir)
        results = [install_result]
        
        if install_result.value > 0:
            # Run build, lint, test in parallel since they all depend on node_modules
            with ThreadPoolExecutor(max_workers=3) as executor:
                futures = {
                    executor.submit(_run_build_check, output_dir): "build",
                    executor.submit(_run_lint_check, output_dir): "lint",
                    executor.submit(_run_test_check, output_dir): "test",
                }
                
                parallel_results = {}
                for future in as_completed(futures):
                    metric_name = futures[future]
                    parallel_results[metric_name] = future.result()
                
                # Add results in consistent order
                results.append(parallel_results["build"])
                results.append(parallel_results["lint"])
                results.append(parallel_results["test"])
        else:
            # Install failed - add placeholder failures for other metrics
            results.extend([
                score_result.ScoreResult(
                    name="next build succeeds",
                    value=0.0,
                    reason="Skipped: install failed"
                ),
                score_result.ScoreResult(
                    name="next lint succeeds",
                    value=0.0,
                    reason="Skipped: install failed"
                ),
                score_result.ScoreResult(
                    name="vitest tests pass",
                    value=0.0,
                    reason="Skipped: install failed"
                ),
            ])
        
        # Overall pass requires ALL metrics to pass
        all_passed = all(result.value > 0.0 for result in results)
        results.append(score_result.ScoreResult(
            name="Overall Pass/Fail",
            value=1.0 if all_passed else 0.0,
            reason="✅ All checks passed" if all_passed else "❌ Some checks failed"
        ))
        
        # Cleanup temp directory if all passed and cleanup is enabled
        if all_passed and self.cleanup_on_success:
            if output_dir and Path(output_dir).exists():
                try:
                    shutil.rmtree(output_dir)
                except Exception:
                    pass  # Ignore cleanup errors
        
        return results


class LLMDurationMetric(base_metric.BaseMetric):
    """Metric that tracks the time it takes for the LLM call in the trace.
    
    This metric uses the task_span parameter to access the agent's trajectory
    and find the LLM span to extract its duration.
    """
    
    def __init__(self, name: str = "LLM Call Duration (seconds)"):
        super().__init__(name)
    
    def _find_llm_span(self, span: SpanModel) -> SpanModel | None:
        """Recursively find the LLM span in the trace hierarchy."""
        # Check if this span is an LLM span
        if span.type == "llm":
            return span
        
        # Recursively search nested spans
        if span.spans:
            for nested_span in span.spans:
                result = self._find_llm_span(nested_span)
                if result:
                    return result
        
        return None
    
    def _calculate_duration(self, span: SpanModel) -> float | None:
        """Calculate duration in seconds from span start and end times."""
        if span.start_time and span.end_time:
            # Both are datetime objects, calculate difference
            delta = span.end_time - span.start_time
            return delta.total_seconds()
        return None
    
    def score(
        self,
        task_span: SpanModel,
        **kwargs: Any,
    ) -> score_result.ScoreResult:
        """Score based on LLM call duration.
        
        Args:
            task_span: The SpanModel containing the agent's trajectory
            
        Returns:
            ScoreResult with the LLM call duration in seconds
        """
        # Find the LLM span in the trajectory
        llm_span = self._find_llm_span(task_span)
        
        if not llm_span:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason="No LLM span found in trace"
            )
        
        # Calculate duration
        duration = self._calculate_duration(llm_span)
        
        if duration is None:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason="Could not calculate duration - missing start/end times"
            )
        
        return score_result.ScoreResult(
            name=self.name,
            value=duration,
            reason=f"LLM call took {duration:.2f} seconds"
        )


def create_nextjs_metrics(cleanup_on_success: bool = True) -> list[base_metric.BaseMetric]:
    """Create all Next.js evaluation metrics.
    
    Returns a list containing the comprehensive AllNextJSMetrics which runs:
    1. pnpm install (shared dependencies)
    2. next build (parallel)
    3. next lint (parallel)
    4. vitest run (parallel)
    5. Overall Pass/Fail
    
    Args:
        cleanup_on_success: If True, delete temp directory after successful evaluation
    """
    return [AllNextJSMetrics(cleanup_on_success=cleanup_on_success)]
