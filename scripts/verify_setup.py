#!/usr/bin/env python3
"""
Setup verification script
Standalone script to verify environment setup
"""
import sys
import io
# Fix Windows console encoding
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

import os
import subprocess
from pathlib import Path
from typing import List, Tuple

# Colors for output (use ASCII-safe characters for Windows)
GREEN = '\033[92m'
RED = '\033[91m'
YELLOW = '\033[93m'
RESET = '\033[0m'

# Use ASCII characters instead of Unicode for Windows compatibility
CHECK = '[OK]'
CROSS = '[FAIL]'
WARN = '[WARN]'


def print_success(message: str):
    """Print success message"""
    print(f"{GREEN}{CHECK}{RESET} {message}")


def print_error(message: str):
    """Print error message"""
    print(f"{RED}{CROSS}{RESET} {message}")


def print_warning(message: str):
    """Print warning message"""
    print(f"{YELLOW}{WARN}{RESET} {message}")


def check_python_version() -> bool:
    """Check Python version"""
    version = sys.version_info
    print(f"Python Version: {version.major}.{version.minor}.{version.micro}")
    
    if version >= (3, 8):
        print_success("Python version is compatible (3.8+)")
        return True
    else:
        print_error("Python version must be 3.8 or higher")
        return False


def check_poetry() -> bool:
    """Check Poetry installation"""
    try:
        result = subprocess.run(
            ['poetry', '--version'],
            capture_output=True,
            text=True,
            check=True
        )
        print_success(f"Poetry installed: {result.stdout.strip()}")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print_error("Poetry not found")
        print("  Install from: https://python-poetry.org/docs/#installation")
        return False


def check_project_structure(project_root: Path) -> Tuple[bool, List[str]]:
    """Check project directory structure"""
    required_dirs = [
        'domain', 'application', 'ports', 'infrastructure',
        'prompts', 'data', 'notebooks'
    ]
    required_files = ['pyproject.toml', 'main.py', 'README.md']
    
    missing = []
    
    for dir_name in required_dirs:
        if (project_root / dir_name).exists():
            print_success(f"Directory exists: {dir_name}/")
        else:
            print_error(f"Missing directory: {dir_name}/")
            missing.append(dir_name)
    
    for file_name in required_files:
        if (project_root / file_name).exists():
            print_success(f"File exists: {file_name}")
        else:
            print_error(f"Missing file: {file_name}")
            missing.append(file_name)
    
    return len(missing) == 0, missing


def check_dependencies() -> Tuple[bool, List[str]]:
    """Check critical dependencies"""
    # Map package names to their import names
    package_imports = {
        'pydantic': 'pydantic',
        'requests': 'requests',
        'beautifulsoup4': 'bs4',  # beautifulsoup4 installs as bs4
        'chromadb': 'chromadb',
        'sentence_transformers': 'sentence_transformers',
        'openai': 'openai',
        'anthropic': 'anthropic',
        'langchain': 'langchain',
        'textblob': 'textblob',
        'nltk': 'nltk'
    }
    
    missing = []
    installed = []
    
    for package, import_name in package_imports.items():
        try:
            __import__(import_name)
            print_success(f"{package} installed")
            installed.append(package)
        except ImportError:
            print_error(f"{package} NOT installed")
            missing.append(package)
    
    print(f"\nInstalled: {len(installed)}/{len(package_imports)}")
    return len(missing) == 0, missing


def check_pydantic() -> bool:
    """Check Pydantic version"""
    try:
        import pydantic
        version = pydantic.__version__
        print_success(f"Pydantic version: {version}")
        
        major_version = int(version.split('.')[0])
        if major_version >= 2:
            print_success("Pydantic v2 detected (correct version)")
            return True
        else:
            print_warning("Pydantic v1 detected. This project requires Pydantic v2+")
            return False
    except ImportError:
        print_error("Pydantic not installed")
        return False


def check_env_variables() -> bool:
    """Check environment variables"""
    from dotenv import load_dotenv
    
    project_root = Path(__file__).parent.parent
    env_path = project_root / '.env'
    
    if env_path.exists():
        load_dotenv(env_path)
        print_success(".env file found and loaded")
    else:
        print_warning(".env file not found (optional, but recommended)")
    
    provider = os.getenv('LLM_PROVIDER', 'openai')
    valid = True
    
    print("\nRequired Environment Variables:")
    if provider == 'openai':
        if os.getenv('OPENAI_API_KEY'):
            print_success("OPENAI_API_KEY is set")
        else:
            print_error("OPENAI_API_KEY is NOT set (required for OpenAI)")
            valid = False
    elif provider == 'anthropic':
        if os.getenv('ANTHROPIC_API_KEY'):
            print_success("ANTHROPIC_API_KEY is set")
        else:
            print_error("ANTHROPIC_API_KEY is NOT set (required for Anthropic)")
            valid = False
    
    return valid


def check_imports(project_root: Path) -> Tuple[bool, List[str]]:
    """Check module imports"""
    sys.path.insert(0, str(project_root))
    
    modules_to_test = [
        ('domain.entities.blog_post', 'BlogPost'),
        ('domain.value_objects.theme', 'Theme'),
        ('domain.value_objects.sentiment', 'Sentiment'),
        ('infrastructure.config.config', 'Config'),
    ]
    
    failed = []
    
    for module_name, class_name in modules_to_test:
        try:
            module = __import__(module_name, fromlist=[class_name])
            getattr(module, class_name)
            print_success(f"{module_name}.{class_name}")
        except Exception as e:
            print_error(f"{module_name}.{class_name} - {str(e)[:50]}")
            failed.append((module_name, class_name))
    
    return len(failed) == 0, failed


def main():
    """Main verification function"""
    print("=" * 60)
    print("Setup Verification")
    print("=" * 60)
    
    project_root = Path(__file__).parent.parent
    
    checks = []
    
    print("\n[1] Python Version")
    print("-" * 60)
    checks.append(("Python Version", check_python_version()))
    
    print("\n[2] Poetry Installation")
    print("-" * 60)
    checks.append(("Poetry", check_poetry()))
    
    print("\n[3] Project Structure")
    print("-" * 60)
    structure_ok, missing = check_project_structure(project_root)
    checks.append(("Project Structure", structure_ok))
    
    print("\n[4] Dependencies")
    print("-" * 60)
    deps_ok, missing_deps = check_dependencies()
    checks.append(("Dependencies", deps_ok))
    
    print("\n[5] Pydantic Version")
    print("-" * 60)
    checks.append(("Pydantic", check_pydantic()))
    
    print("\n[6] Environment Variables")
    print("-" * 60)
    checks.append(("Environment Variables", check_env_variables()))
    
    print("\n[7] Module Imports")
    print("-" * 60)
    imports_ok, failed_imports = check_imports(project_root)
    checks.append(("Module Imports", imports_ok))
    
    # Summary
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    
    passed = sum(1 for _, ok in checks if ok)
    total = len(checks)
    
    for name, ok in checks:
        status = "PASS" if ok else "FAIL"
        symbol = GREEN + "✓" + RESET if ok else RED + "✗" + RESET
        print(f"{symbol} {name}: {status}")
    
    print(f"\n{passed}/{total} checks passed")
    
    if passed == total:
        print_success("All checks passed! You're ready to proceed.")
        return 0
    else:
        print_error("Some checks failed. Please fix the issues above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())

