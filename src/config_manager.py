"""Configuration Manager - Metadata-Driven Rule Engine"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import yaml

# Resolve absolute path relative to src/ directory to prevent working directory bugs
BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config" / "contracts_config.yaml"


class ConfigManager:

  _instance = None
  _config = None

  def __new__(cls):
    if cls._instance is None:
      cls._instance = super().__new__(cls)
      cls._load_config()
    return cls._instance

  @classmethod
  def _load_config(cls):
    if not CONFIG_PATH.exists():
      raise FileNotFoundError(
          f"Config metadata file not found: {CONFIG_PATH.resolve()}"
      )
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
      cls._config = yaml.safe_load(f) or {}

  @classmethod
  def reload(cls):
    cls._load_config()

  def get_contract_type(self, contract_type: str) -> Optional[Dict[str, Any]]:
    types = self._config.get("contract_types", {})
    return types.get(contract_type.upper()) or types.get(contract_type)

  def list_contract_types(self) -> List[str]:
    return list(self._config.get("contract_types", {}).keys())

  def get_workflow_rules(self, contract_type: str) -> Dict[str, Any]:
    ct = self.get_contract_type(contract_type)
    if not ct:
      return {}
    return ct.get("workflow_rules", ct)

  def get_alert_window_days(
      self, contract_type: str, therapeutic_area: Optional[str] = None
  ) -> int:
    if therapeutic_area and "therapeutic_areas" in self._config:
      ta = self._config["therapeutic_areas"].get(therapeutic_area.upper())
      if ta and ta.get("alert_window_days_override"):
        return ta["alert_window_days_override"]

    rules = self.get_workflow_rules(contract_type)
    return rules.get(
        "alert_window_days", rules.get("default_alert_window_days", 30)
    )

  def get_defer_days(self, contract_type: str) -> int:
    rules = self.get_workflow_rules(contract_type)
    return rules.get("defer_days", rules.get("default_defer_days", 7))

  def get_renewal_duration_days(
      self, contract_type: str, phase: Optional[str] = None
  ) -> int:
    rules = self.get_workflow_rules(contract_type)
    base = rules.get(
        "renewal_duration_days", rules.get("default_renewal_days", 365)
    )

    if phase and "phases" in self._config:
      ph = self._config["phases"].get(phase.upper())
      if ph:
        return int(base * ph.get("renewal_duration_multiplier", 1.0))
    return base

  def get_reviewer_email(
      self, therapeutic_area: str, contract_type: Optional[str] = None
  ) -> str:
    """Returns assigned reviewer email based on routing rules and therapeutic area."""
    routing = self._config.get("routing_rules", {}).get(
        "therapeutic_area_reviewers", {}
    )

    if therapeutic_area in routing:
      return routing[therapeutic_area]

    if "therapeutic_areas" in self._config:
      ta = self._config["therapeutic_areas"].get(therapeutic_area.upper())
      if ta and ta.get("reviewer_email"):
        return ta["reviewer_email"]

    return routing.get("General", "legal.team@pharma.com")

  def validate_contract_metadata(
      self, metadata: Dict[str, Any]
  ) -> Tuple[List[str], List[str]]:
    errors = []
    c_type = metadata.get("contract_type", "CTA").upper()

    valid_types = [t.upper() for t in self.list_contract_types()]
    if c_type not in valid_types:
      errors.append(f"Invalid contract_type: {c_type}")

    return errors, []


config = ConfigManager()