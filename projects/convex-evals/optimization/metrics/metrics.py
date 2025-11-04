import os
import subprocess
import re
import tempfile
from typing import Any, Dict
from opik.evaluation.metrics import base_metric, score_result


# Helper functions for parsing and writing LLM output to filesystem
def _parse_output_to_files(output: str) -> Dict[str, str]:
    """Parse the LLM output to extract files."""
    files = {}
    pattern = r'##\s+([^\n]+)\n```[^\n]*\n(.*?)\n```'
    matches = re.findall(pattern, output, re.DOTALL)
    
    for file_path, content in matches:
        file_path = file_path.strip()
        content = content.strip()
        files[file_path] = content
    
    if not files:
        pattern = r'#\s+([^\n]+)\n```[^\n]*\n(.*?)\n```'
        matches = re.findall(pattern, output, re.DOTALL)
        for file_path, content in matches:
            file_path = file_path.strip()
            content = content.strip()
            files[file_path] = content
    
    if not files:
        raise Exception("No files found in output. Expected markdown format with ## filename headers.")
    
    return files


def _write_filesystem(project_dir: str, files: Dict[str, str]):
    """Write the parsed files to the filesystem."""
    project_dir_abs = os.path.abspath(project_dir)
    
    for relative_path, file_content in files.items():
        file_path = os.path.normpath(os.path.join(project_dir_abs, relative_path))
        
        if not file_path.startswith(project_dir_abs):
            raise Exception(f"Invalid filesystem output: {file_path} is not in {project_dir_abs}")
        
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w") as f:
            f.write(file_content)


class ConvexInstallMetric(base_metric.BaseMetric):
    """Metric 2: bun install succeeds"""
    
    def __init__(self, name: str = "bun install succeeds"):
        super().__init__(name)
    
    def score(self, input: str, output: str, expected: Dict[str, str], **kwargs: Any) -> score_result.ScoreResult:
        try:
            parsed_output = _parse_output_to_files(output)
            
            with tempfile.TemporaryDirectory() as temp_dir:
                project_dir = os.path.join(temp_dir, "test_project")
                os.makedirs(project_dir, exist_ok=True)
                _write_filesystem(project_dir, parsed_output)
                
                return self._install_dependencies(project_dir)
        except Exception as e:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason=f"Setup failed: {str(e)}"
            )
    
    def _install_dependencies(self, project_dir: str) -> score_result.ScoreResult:
        """Install dependencies using bun install."""
        try:
            cmd = ["bun", "install"]
            result = subprocess.run(
                cmd,
                cwd=project_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                encoding="utf-8",
                timeout=120
            )
            
            if result.returncode != 0:
                return score_result.ScoreResult(
                    name=self.name,
                    value=0.0,
                    reason=f"bun install failed: {result.stdout}"
                )
            
            return score_result.ScoreResult(
                name=self.name,
                value=1.0,
                reason="Dependencies installed successfully"
            )
            
        except subprocess.TimeoutExpired:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason="bun install timed out after 2 minutes"
            )
        except Exception as e:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason=f"bun install error: {str(e)}"
            )


class ConvexCodegenMetric(base_metric.BaseMetric):
    """Metric 3: convex codegen succeeds"""
    
    def __init__(self, name: str = "convex codegen succeeds"):
        super().__init__(name)
    
    def score(self, input: str, output: str, expected: Dict[str, str], **kwargs: Any) -> score_result.ScoreResult:
        try:
            parsed_output = _parse_output_to_files(output)
            
            with tempfile.TemporaryDirectory() as temp_dir:
                project_dir = os.path.join(temp_dir, "test_project")
                os.makedirs(project_dir, exist_ok=True)
                _write_filesystem(project_dir, parsed_output)
                
                # Install dependencies first
                install_result = ConvexInstallMetric()._install_dependencies(project_dir)
                if install_result.value == 0.0:
                    return score_result.ScoreResult(
                        name=self.name,
                        value=0.0,
                        reason="Cannot run codegen: bun install failed"
                    )
                
                return self._generate_code(project_dir)
        except Exception as e:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason=f"Setup failed: {str(e)}"
            )
    
    def _generate_code(self, project_dir: str) -> score_result.ScoreResult:
        """Generate Convex code using convex codegen."""
        try:
            # NOTE: We are using a specific version of the Convex CLI to avoid the issue
            # with the fact that the latest version of the Convex CLI requires a deployment to be
            # set.
            cmd = ["bunx", "convex@1.16.0", "codegen", "--typecheck", "disable", "--init"]
            result = subprocess.run(
                cmd,
                cwd=project_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                encoding="utf-8",
                timeout=60
            )
            
            if result.returncode != 0:
                return score_result.ScoreResult(
                    name=self.name,
                    value=0.0,
                    reason=f"convex codegen failed: {result.stdout}"
                )
            
            return score_result.ScoreResult(
                name=self.name,
                value=1.0,
                reason="Code generation completed successfully"
            )
            
        except subprocess.TimeoutExpired:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason="convex codegen timed out"
            )
        except Exception as e:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason=f"convex codegen error: {str(e)}"
            )


class ConvexTypecheckMetric(base_metric.BaseMetric):
    """Metric 4: Passes tsc"""
    
    def __init__(self, name: str = "Passes tsc"):
        super().__init__(name)
    
    def score(self, input: str, output: str, expected: Dict[str, str], **kwargs: Any) -> score_result.ScoreResult:
        try:
            parsed_output = _parse_output_to_files(output)
            
            with tempfile.TemporaryDirectory() as temp_dir:
                project_dir = os.path.join(temp_dir, "test_project")
                os.makedirs(project_dir, exist_ok=True)
                _write_filesystem(project_dir, parsed_output)
                
                # Run prerequisites
                install_result = ConvexInstallMetric()._install_dependencies(project_dir)
                if install_result.value == 0.0:
                    return score_result.ScoreResult(
                        name=self.name,
                        value=0.0,
                        reason="Cannot run tsc: bun install failed"
                )
                
                codegen_result = ConvexCodegenMetric()._generate_code(project_dir)
                if codegen_result.value == 0.0:
                    return score_result.ScoreResult(
                        name=self.name,
                        value=0.0,
                        reason="Cannot run tsc: convex codegen failed"
                )
                
                return self._typecheck_code(project_dir)
        except Exception as e:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason=f"Setup failed: {str(e)}"
            )
    
    def _typecheck_code(self, project_dir: str) -> score_result.ScoreResult:
        """Run TypeScript compilation check."""
        try:
            convex_dir = os.path.join(project_dir, "convex")
            if not os.path.exists(convex_dir):
                return score_result.ScoreResult(
                    name=self.name,
                    value=0.0,
                    reason="No convex directory found"
                )
            
            cmd = ["bunx", "tsc", "-noEmit", "-p", convex_dir]
            result = subprocess.run(
                cmd,
                cwd=project_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                encoding="utf-8",
                timeout=60
            )
            
            if result.returncode != 0:
                return score_result.ScoreResult(
                    name=self.name,
                    value=0.0,
                    reason=f"TypeScript compilation failed: {result.stdout}"
                )
            
            return score_result.ScoreResult(
                name=self.name,
                value=1.0,
                reason="TypeScript compilation successful"
            )
            
        except subprocess.TimeoutExpired:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason="TypeScript compilation timed out"
            )
        except Exception as e:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason=f"TypeScript compilation error: {str(e)}"
            )


class ConvexESLintMetric(base_metric.BaseMetric):
    """Metric 5: Passes eslint"""
    
    def __init__(self, name: str = "Passes eslint"):
        super().__init__(name)
    
    def score(self, input: str, output: str, expected: Dict[str, str], **kwargs: Any) -> score_result.ScoreResult:
        try:
            parsed_output = _parse_output_to_files(output)
            
            with tempfile.TemporaryDirectory() as temp_dir:
                project_dir = os.path.join(temp_dir, "test_project")
                os.makedirs(project_dir, exist_ok=True)
                _write_filesystem(project_dir, parsed_output)
                
                # Run prerequisites
                install_result = ConvexInstallMetric()._install_dependencies(project_dir)
                if install_result.value == 0.0:
                    return score_result.ScoreResult(
                        name=self.name,
                        value=0.0,
                        reason="Cannot run eslint: bun install failed"
                    )
                
                codegen_result = ConvexCodegenMetric()._generate_code(project_dir)
                if codegen_result.value == 0.0:
                    return score_result.ScoreResult(
                        name=self.name,
                        value=0.0,
                        reason="Cannot run eslint: convex codegen failed"
                    )
                
                return self._lint_code(project_dir)
        except Exception as e:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason=f"Setup failed: {str(e)}"
            )
    
    def _lint_code(self, project_dir: str) -> score_result.ScoreResult:
        """Run ESLint on the code exactly like Convex does."""
        try:
            # Use the eslint.config.mjs file from the optimizer directory
            optimizer_dir = os.path.dirname(os.path.abspath(__file__))
            eslint_config_path = os.path.join(optimizer_dir, "eslint.config.mjs")
            
            if not os.path.exists(eslint_config_path):
                return score_result.ScoreResult(
                    name=self.name,
                    value=0.0,
                    reason=f"ESLint config not found at {eslint_config_path}"
                )
            
            # Use EXACT same command as Convex: bunx eslint -c <config> convex
            cmd = ["bunx", "eslint", "-c", eslint_config_path, "convex"]
            result = subprocess.run(
                cmd,
                cwd=project_dir,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                encoding="utf-8",
                timeout=60
            )
            
            if result.returncode != 0:
                return score_result.ScoreResult(
                    name=self.name,
                    value=0.0,
                    reason=f"ESLint failed: {result.stdout}"
                )
            
            return score_result.ScoreResult(
                name=self.name,
                value=1.0,
                reason="ESLint passed successfully"
            )
            
        except subprocess.TimeoutExpired:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason="ESLint timed out"
            )
        except Exception as e:
            return score_result.ScoreResult(
                name=self.name,
                value=0.0,
                reason=f"ESLint error: {str(e)}"
            )


class AllConvexMetrics(base_metric.BaseMetric):
    """Comprehensive Convex evaluation metric that runs all checks and returns individual + overall scores."""
    
    def __init__(self, name: str = "Convex Comprehensive Evaluation"):
        super().__init__(name)
        self.install_metric = ConvexInstallMetric()
        self.codegen_metric = ConvexCodegenMetric()
        self.typecheck_metric = ConvexTypecheckMetric()
        self.eslint_metric = ConvexESLintMetric()
    
    def score(self, input: str, output: str, expected_output: Dict[str, str], **kwargs: Any) -> list[score_result.ScoreResult]:
        """Run all Convex evaluation checks and return array of ScoreResult objects."""
        results = []

        results.append(self.install_metric.score(input, output, expected_output))
        results.append(self.codegen_metric.score(input, output, expected_output))
        results.append(self.typecheck_metric.score(input, output, expected_output))
        results.append(self.eslint_metric.score(input, output, expected_output))
        
        # Overall pass requires ALL metrics to pass (value > 0)
        all_passed = all(result.value > 0.0 for result in results)
        results.append(score_result.ScoreResult(
            name="Overall Pass/Fail",
            value=1.0 if all_passed else 0.0,
            reason="✅ All checks passed" if all_passed else "❌ Some checks failed"
        ))

        return results


# Convenience functions to create metrics
def create_convex_metrics():
    """Create all Convex evaluation metrics.
    
    Returns a list containing the comprehensive AllConvexMetrics which runs:
    1. bun install succeeds
    2. convex codegen succeeds  
    3. Passes tsc
    4. Passes eslint
    7. Overall Pass/Fail
    """
    return [AllConvexMetrics()]
