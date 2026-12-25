"""
Helper functions for Jupyter notebooks
"""
import sys
from pathlib import Path

def setup_notebook_environment():
    """Setup notebook environment - add project root to path and configure logging"""
    # Add project root to path
    project_root = Path().resolve().parent
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
    
    # Configure logging
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print(f"✓ Project root added to path: {project_root}")
    print("✓ Logging configured")
    return project_root

def get_data_dir():
    """Get the data directory path"""
    project_root = Path().resolve().parent
    return project_root / "data" / "raw"

def list_scraped_posts():
    """List all scraped posts in the data directory"""
    data_dir = get_data_dir()
    json_files = list(data_dir.glob("*.json"))
    print(f"Found {len(json_files)} post files in {data_dir}")
    return json_files

