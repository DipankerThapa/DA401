"""Input and output safeguards; these checks do not change research estimates."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATEGORY_COUNTS = {
    "breakfast_cereals": 4740, "yogurts": 5363,
    "bars": 1140, "packaged_snacks": 6032,
}


def validate_cohort(data, expected_counts=None):
    """Fail before modeling if the fixed cohort's identifiers or coding changed."""
    counts = CATEGORY_COUNTS if expected_counts is None else expected_counts
    required = {"code", "category", "nutriscore_grade", "organic_cue", "no_added_sugar_cue"}
    missing = required - set(data.columns)
    if missing:
        raise ValueError("Missing cohort columns: " + ", ".join(sorted(missing)))
    if data.code.isna().any() or not data.code.map(lambda x: isinstance(x, str) and x.isdigit()).all():
        raise ValueError("Product codes must be nonempty digit strings; preserve leading zeros")
    if data.code.duplicated().any():
        raise ValueError("Duplicate product codes in cohort")
    if data.category.isna().any() or data.category.value_counts().to_dict() != counts:
        raise ValueError("Category counts differ from the fixed cohort")
    if not data.nutriscore_grade.isin(list("abcde")).all():
        raise ValueError("Nutri-Score grades must be a through e")
    for cue in ("organic_cue", "no_added_sugar_cue"):
        if not data[cue].isin([0, 1]).all():
            raise ValueError(cue + " must contain only recorded-tag indicators 0 or 1")


def check_output_path(path, root=ROOT):
    """Keep generated runs out of source, reference, and archived-result folders."""
    path, root = Path(path).resolve(), Path(root).resolve()
    protected = [root / name for name in ("data", "figures", "writing", "code", "docs", "tests", ".git")]
    if path == root or root in path.parents and any(p == path or p in path.parents for p in protected):
        raise ValueError("Use a new results/ run directory or an empty directory outside the repository")
    return path


def prepare_output_directory(path, root=ROOT):
    """Require an empty destination so reruns cannot replace saved research outputs."""
    path = check_output_path(path, root)
    if path.exists() and (not path.is_dir() or any(path.iterdir())):
        raise FileExistsError("Output directory is not empty; choose a new run directory: " + str(path))
    path.mkdir(parents=True, exist_ok=True)
    return path


def protect_review_sheets(directory):
    """Refuse to replace existing reviewer CSVs, including partially completed ones."""
    existing = sorted(Path(directory).glob("reviewer_*.csv"))
    if existing:
        raise FileExistsError("Review sheets already exist. Use the isolated legacy runner; never overwrite completed reviews.")
