# Poetry Setup Guide

This project uses [Poetry](https://python-poetry.org/) for dependency management.

## Why Poetry?

- **Dependency Resolution**: Automatically resolves and locks dependencies
- **Virtual Environment Management**: Automatically creates and manages virtual environments
- **Reproducible Builds**: `poetry.lock` ensures everyone uses the same dependency versions
- **Better Project Structure**: `pyproject.toml` is the modern Python standard
- **Easy Publishing**: Built-in support for packaging and publishing

## Installation

### Install Poetry

**Windows (PowerShell):**
```powershell
(Invoke-WebRequest -Uri https://install.python-poetry.org -UseBasicParsing).Content | python -
```

**macOS/Linux:**
```bash
curl -sSL https://install.python-poetry.org | python3 -
```

**Or using pip (not recommended but works):**
```bash
pip install poetry
```

### Verify Installation
```bash
poetry --version
```

## Basic Usage

### Install Dependencies
```bash
poetry install
```

This will:
- Create a virtual environment (if it doesn't exist)
- Install all dependencies from `pyproject.toml`
- Create/update `poetry.lock` file

### Activate Virtual Environment
```bash
poetry shell
```

### Run Commands in Virtual Environment
```bash
# Run without activating shell
poetry run python main.py

# Run tests
poetry run pytest

# Run Jupyter
poetry run jupyter notebook
```

### Add Dependencies
```bash
# Add a production dependency
poetry add package-name

# Add a development dependency
poetry add --group dev package-name

# Add with version constraint
poetry add "package-name>=1.0.0,<2.0.0"
```

### Remove Dependencies
```bash
poetry remove package-name
```

### Update Dependencies
```bash
# Update all dependencies
poetry update

# Update specific package
poetry update package-name
```

### Show Dependencies
```bash
# Show dependency tree
poetry show --tree

# Show specific package info
poetry show package-name
```

## Migration from requirements.txt

If you're migrating from `requirements.txt`:

1. **Install Poetry** (see above)

2. **Install dependencies:**
   ```bash
   poetry install
   ```

3. **Use Poetry commands instead of pip:**
   - `pip install package` → `poetry add package`
   - `pip install -r requirements.txt` → `poetry install`
   - `pip freeze > requirements.txt` → `poetry export -f requirements.txt --output requirements.txt` (if needed)

4. **Activate environment:**
   ```bash
   poetry shell
   # Instead of: source venv/bin/activate or venv\Scripts\activate
   ```

## Project Structure

- `pyproject.toml` - Project configuration and dependencies (replaces `setup.py` and `requirements.txt`)
- `poetry.lock` - Locked dependency versions (commit this for reproducible builds)

## Development Workflow

1. **Clone the repository:**
   ```bash
   git clone <repo-url>
   cd opionpickle
   ```

2. **Install dependencies:**
   ```bash
   poetry install
   ```

3. **Activate environment:**
   ```bash
   poetry shell
   ```

4. **Run the application:**
   ```bash
   python main.py
   ```

5. **Add new dependencies as needed:**
   ```bash
   poetry add new-package
   ```

## Troubleshooting

### Poetry not found
Make sure Poetry is in your PATH. On Windows, you may need to restart your terminal or add Poetry to PATH manually.

### Virtual environment issues
```bash
# Remove existing virtual environment
poetry env remove python

# Recreate it
poetry install
```

### Lock file conflicts
```bash
# Update lock file
poetry lock --no-update

# Or update and resolve conflicts
poetry update
```

## Benefits Over pip + requirements.txt

1. **Better Dependency Resolution**: Poetry resolves all dependencies together, avoiding conflicts
2. **Lock File**: `poetry.lock` ensures reproducible builds across different machines
3. **Virtual Environment Management**: No need to manually create/manage venv
4. **Project Metadata**: All project info in one place (`pyproject.toml`)
5. **Modern Standard**: `pyproject.toml` is the PEP 518 standard

## Additional Resources

- [Poetry Documentation](https://python-poetry.org/docs/)
- [Poetry GitHub](https://github.com/python-poetry/poetry)

