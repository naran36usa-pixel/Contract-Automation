from pathlib import Path
from typing import Any, Dict
import yaml


class ContractConfigManager:

  def __init__(self, config_path: str = None):
    if config_path is None:
      # Anchors path relative to root config directory
      self.config_path = (
          Path(__file__).parent.parent / "config" / "contracts_config.yaml"
      )
    else:
      self.config_path = Path(config_path)

    self._config = self._load_config()

  def _load_config(self) -> Dict[str, Any]:
    if not self.config_path.exists():
      raise FileNotFoundError(
          f"Metadata configuration not found at {self.config_path.resolve()}"
      )
    with open(self.config_path, "r", encoding="utf-8") as f:
      return yaml.safe_load(f)

  def resolve_rules(
      self, contract_type: str, therapeutic_area: str, budget: float
  ) -> Dict[str, Any]:
    """Evaluates YAML config against incoming contract parameters."""
    types = self._config.get("contract_types", {})
    if contract_type not in types:
      raise ValueError(f"Unsupported contract type: {contract_type}")

    type_rules = types[contract_type]
    reviewers = self._config.get("routing_rules", {}).get(
        "therapeutic_area_reviewers", {}
    )

    reviewer_email = reviewers.get(
        therapeutic_area, reviewers.get("General", "legal.team@pharma.com")
    )

    exec_threshold = (
        self._config.get("routing_rules", {})
        .get("approval_thresholds", {})
        .get("high_value_usd", 100000)
    )

    return {
        "template_name": type_rules.get("template_name"),
        "alert_window_days": type_rules.get("alert_window_days", 30),
        "defer_days": type_rules.get("default_defer_days", 7),
        "renewal_days": type_rules.get("default_renewal_days", 365),
        "reviewer_email": reviewer_email,
        "requires_exec_approval": budget >= exec_threshold,
    }


# Singleton instance for system-wide execution
config_manager = ContractConfigManager()