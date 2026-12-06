"""Dataset registry management."""
import csv
import json
from datetime import date

from src.config import DATASETS_REGISTRY

REGISTRY_CSV = DATASETS_REGISTRY / "dataset_registry.csv"
REGISTRY_JSON = DATASETS_REGISTRY / "dataset_registry.json"

FIELDS = [
    "dataset_id", "dataset_name", "publisher", "source_url", "documentation_url",
    "publication_date", "collection_period", "geographic_coverage",
    "observations", "fields", "format", "licence", "attribution",
    "registration_required", "restrictions", "retrieval_date",
    "acquisition_status", "intended_use",
]

REGISTRY = [
    {
        "dataset_id": "uci_garment_productivity",
        "dataset_name": "Productivity Prediction of Garment Employees",
        "publisher": "UCI Machine Learning Repository",
        "source_url": "https://archive.ics.uci.edu/dataset/597/productivity+prediction+of+garment+employees",
        "documentation_url": "https://archive.ics.uci.edu/dataset/597/productivity+prediction+of+garment+employees",
        "publication_date": "2020",
        "collection_period": "2015 (daily records)",
        "geographic_coverage": "Bangladesh garment factory",
        "observations": "1197",
        "fields": "15",
        "format": "CSV",
        "licence": "CC BY 4.0",
        "attribution": "UCI ML Repository",
        "registration_required": "No",
        "restrictions": "None stated; cite source",
        "retrieval_date": str(date.today()),
        "acquisition_status": "VERIFIED_DOWNLOADED",
        "intended_use": "Manufacturing productivity prediction and analysis",
    },
    {
        "dataset_id": "mas_impact_report",
        "dataset_name": "MAS Holdings Impact Report (published)",
        "publisher": "MAS Holdings",
        "source_url": "https://www.masholdings.com",
        "documentation_url": "https://www.masholdings.com",
        "publication_date": "Various",
        "collection_period": "Published annual/periodic reports",
        "geographic_coverage": "Sri Lanka / global operations",
        "observations": "Not yet acquired",
        "fields": "Various",
        "format": "PDF",
        "licence": "Publicly published corporate report",
        "attribution": "MAS Holdings (public report)",
        "registration_required": "No",
        "restrictions": "Corporate published data; cite publication",
        "retrieval_date": str(date.today()),
        "acquisition_status": "VERIFIED_LISTED_DOWNLOAD_UNCONFIRMED",
        "intended_use": "Sustainability KPI tracking (company-reported)",
    },
    {
        "dataset_id": "worldbank_enterprise_survey_sl",
        "dataset_name": "World Bank Enterprise Survey - Sri Lanka",
        "publisher": "World Bank",
        "source_url": "https://www.enterprisesurveys.org",
        "documentation_url": "https://www.enterprisesurveys.org/en/enterprise-surveys",
        "publication_date": "2025 wave",
        "collection_period": "Survey wave",
        "geographic_coverage": "Sri Lanka",
        "observations": "Microdata (registration required)",
        "fields": "Various",
        "format": "Stata/CSV",
        "licence": "World Bank terms; registration required",
        "attribution": "World Bank Enterprise Surveys",
        "registration_required": "Yes",
        "restrictions": "Microdata access subject to registration and terms",
        "retrieval_date": str(date.today()),
        "acquisition_status": "VERIFIED_ACCESS_RESTRICTED",
        "intended_use": "HR and finance industry indicators",
    },
    {
        "dataset_id": "ilostat_sl",
        "dataset_name": "ILOSTAT Sri Lanka labour statistics",
        "publisher": "ILO",
        "source_url": "https://ilostat.ilo.org",
        "documentation_url": "https://ilostat.ilo.org",
        "publication_date": "Ongoing",
        "collection_period": "Time series",
        "geographic_coverage": "Sri Lanka",
        "observations": "Time series",
        "fields": "Various",
        "format": "CSV/API",
        "licence": "ILO terms",
        "attribution": "ILO ILOSTAT",
        "registration_required": "No (API available)",
        "restrictions": "Attribution required",
        "retrieval_date": str(date.today()),
        "acquisition_status": "VERIFIED_LISTED_DOWNLOAD_UNCONFIRMED",
        "intended_use": "HR workforce analytics",
    },
    {
        "dataset_id": "un_comtrade_apparel",
        "dataset_name": "UN Comtrade apparel trade (HS 61/62)",
        "publisher": "UN Statistics Division",
        "source_url": "https://comtradeplus.un.org",
        "documentation_url": "https://comtradeplus.un.org",
        "publication_date": "Ongoing",
        "collection_period": "Historical trade",
        "geographic_coverage": "Global incl. Sri Lanka",
        "observations": "Large",
        "fields": "Various",
        "format": "CSV/API",
        "licence": "UN terms",
        "attribution": "UN Comtrade",
        "registration_required": "API key (free tier)",
        "restrictions": "Rate limits",
        "retrieval_date": str(date.today()),
        "acquisition_status": "VERIFIED_LISTED_DOWNLOAD_UNCONFIRMED",
        "intended_use": "Supply chain export analysis",
    },
    {
        "dataset_id": "aitex_fabric",
        "dataset_name": "AITEX Fabric Image Database",
        "publisher": "AITEX",
        "source_url": "https://www.aitex.es",
        "documentation_url": "https://www.aitex.es",
        "publication_date": "Research dataset",
        "collection_period": "N/A",
        "geographic_coverage": "Spain",
        "observations": "Image set",
        "fields": "Images + labels",
        "format": "Images",
        "licence": "Research use (verify)",
        "attribution": "AITEX",
        "registration_required": "Yes",
        "restrictions": "Verify reuse rights before redistribution",
        "retrieval_date": str(date.today()),
        "acquisition_status": "NOT_VERIFIED",
        "intended_use": "Quality defect detection (future)",
    },
]


def write_registry():
    DATASETS_REGISTRY.mkdir(parents=True, exist_ok=True)
    with open(REGISTRY_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in REGISTRY:
            w.writerow(r)
    with open(REGISTRY_JSON, "w", encoding="utf-8") as f:
        json.dump(REGISTRY, f, indent=2)


def read_registry():
    if not REGISTRY_CSV.exists():
        write_registry()
    with open(REGISTRY_CSV, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


if __name__ == "__main__":
    write_registry()
    print("Registry written")
