"""Manufacturing dataset schema and column mappings."""
from dataclasses import dataclass


@dataclass
class ColumnSchema:
    """Schema definition for a single column."""
    name: str
    dtype: str
    description: str
    unit: str
    display_name: str
    missing_count: int
    valid_range: tuple | None = None
    categories: list[str] | None = None


# Verified schema from UCI Garment Productivity Dataset
GARMENT_SCHEMA = {
    "date": ColumnSchema(
        name="date",
        dtype="datetime64[ns]",
        description="Production date",
        unit="date",
        display_name="Production Date",
        missing_count=0,
    ),
    "quarter": ColumnSchema(
        name="quarter",
        dtype="object",
        description="Production quarter/period",
        unit="categorical",
        display_name="Production Period",
        missing_count=0,
        categories=["Quarter1", "Quarter2", "Quarter3", "Quarter4", "Quarter5"],
    ),
    "department": ColumnSchema(
        name="department",
        dtype="object",
        description="Production department (source contains 'finishing', 'finishing ', 'sweing')",
        unit="categorical",
        display_name="Department",
        missing_count=0,
        categories=["finishing", "finishing ", "sweing"],
    ),
    "day": ColumnSchema(
        name="day",
        dtype="object",
        description="Day of week",
        unit="categorical",
        display_name="Day of Week",
        missing_count=0,
        categories=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    ),
    "team": ColumnSchema(
        name="team",
        dtype="int64",
        description="Production team identifier (1-12)",
        unit="categorical",
        display_name="Production Team",
        missing_count=0,
        categories=[str(i) for i in range(1, 13)],
    ),
    "targeted_productivity": ColumnSchema(
        name="targeted_productivity",
        dtype="float64",
        description="Targeted productivity level (decimal proportion, e.g., 0.75 = 75%)",
        unit="proportion",
        display_name="Targeted Productivity",
        missing_count=0,
        valid_range=(0.0, 1.0),
    ),
    "smv": ColumnSchema(
        name="smv",
        dtype="float64",
        description="Standard Minute Value - time standard for the operation",
        unit="minutes",
        display_name="Standard Minute Value (SMV)",
        missing_count=0,
        valid_range=(0.0, None),
    ),
    "wip": ColumnSchema(
        name="wip",
        dtype="float64",
        description="Work in Progress - units in production pipeline",
        unit="count",
        display_name="Work in Progress (WIP)",
        missing_count=506,
        valid_range=(0.0, None),
    ),
    "over_time": ColumnSchema(
        name="over_time",
        dtype="int64",
        description="Overtime minutes worked",
        unit="minutes",
        display_name="Overtime (minutes)",
        missing_count=0,
        valid_range=(0, None),
    ),
    "incentive": ColumnSchema(
        name="incentive",
        dtype="int64",
        description="Financial incentive amount in Bangladesh Taka (BDT)",
        unit="BDT",
        display_name="Financial Incentive (BDT)",
        missing_count=0,
        valid_range=(0, None),
    ),
    "idle_time": ColumnSchema(
        name="idle_time",
        dtype="float64",
        description="Idle time in minutes",
        unit="minutes",
        display_name="Idle Time (minutes)",
        missing_count=0,
        valid_range=(0.0, None),
    ),
    "idle_men": ColumnSchema(
        name="idle_men",
        dtype="int64",
        description="Number of idle workers",
        unit="count",
        display_name="Idle Workers",
        missing_count=0,
        valid_range=(0, None),
    ),
    "no_of_style_change": ColumnSchema(
        name="no_of_style_change",
        dtype="int64",
        description="Number of style changes during the shift",
        unit="count",
        display_name="Number of Style Changes",
        missing_count=0,
        valid_range=(0, None),
    ),
    "no_of_workers": ColumnSchema(
        name="no_of_workers",
        dtype="float64",
        description="Number of workers in the team",
        unit="count",
        display_name="Number of Workers",
        missing_count=0,
        valid_range=(0.0, None),
    ),
    "actual_productivity": ColumnSchema(
        name="actual_productivity",
        dtype="float64",
        description="Actual productivity achieved (decimal proportion, e.g., 0.80 = 80%)",
        unit="proportion",
        display_name="Actual Productivity",
        missing_count=0,
        valid_range=(0.0, None),
    ),
}

# Display name mapping for consistent UI labels
DISPLAY_LABELS = {col: schema.display_name for col, schema in GARMENT_SCHEMA.items()}

# Unit mapping for consistent formatting
UNITS = {col: schema.unit for col, schema in GARMENT_SCHEMA.items()}

# Department display normalisation (source -> display)
DEPARTMENT_DISPLAY_MAP = {
    "finishing": "Finishing",
    "finishing ": "Finishing",
    "sweing": "Sewing",
}

# Quarter ordering
QUARTER_ORDER = ["Quarter1", "Quarter2", "Quarter3", "Quarter4", "Quarter5"]

# Day of week ordering
DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# Numerical columns for correlation analysis
NUMERICAL_COLUMNS = [
    "targeted_productivity", "smv", "wip", "over_time", "incentive",
    "idle_time", "idle_men", "no_of_style_change", "no_of_workers", "actual_productivity"
]

# Categorical columns
CATEGORICAL_COLUMNS = ["quarter", "department", "day", "team"]

# All columns
ALL_COLUMNS = list(GARMENT_SCHEMA.keys())


def get_display_name(column: str) -> str:
    """Get display name for a column."""
    return DISPLAY_LABELS.get(column, column.replace("_", " ").title())


def get_unit(column: str) -> str:
    """Get unit for a column."""
    return UNITS.get(column, "")


def normalise_department(dept: str) -> str:
    """Normalise department for display only."""
    return DEPARTMENT_DISPLAY_MAP.get(dept, dept)


def validate_schema(df) -> dict:
    """Validate dataframe against expected schema."""
    issues = []
    for col, schema in GARMENT_SCHEMA.items():
        if col not in df.columns:
            issues.append(f"Missing column: {col}")
        elif schema.valid_range and schema.dtype in ("float64", "int64"):
            min_val, max_val = schema.valid_range
            if min_val is not None:
                below = (df[col] < min_val).sum()
                if below > 0:
                    issues.append(f"{col}: {below} values below minimum {min_val}")
            if max_val is not None:
                above = (df[col] > max_val).sum()
                if above > 0:
                    issues.append(f"{col}: {above} values above maximum {max_val}")
    return {"valid": len(issues) == 0, "issues": issues}


# For backward compatibility
COLUMN_LABELS = DISPLAY_LABELS
