"""Contract document generator v2 — metadata-driven templates."""
from pathlib import Path
from datetime import datetime
from docx import Document
from src.config_manager import config


class ContractGenerator:
    @staticmethod
    def generate(contract: dict, new_expiry_date: str, metadata: dict = None) -> str:
        """Generate renewal contract with metadata-aware template."""
        metadata = metadata or {}
        contract_type = metadata.get("contract_type", "CTA")
        therapeutic_area = metadata.get("therapeutic_area", "")
        phase = metadata.get("phase", "")

        # Resolve template from config
        ct_config = config.get_contract_type(contract_type)
        if not ct_config:
            raise ValueError(f"Unknown contract type: {contract_type}")

        template_filename = ct_config["template"]["filename"]
        template_path = Path(template_filename)

        if not template_path.exists():
            # Fallback: create a minimal template
            doc = Document()
            doc.add_heading(f"{ct_config['display_name']} Renewal", 0)
        else:
            doc = Document(template_path)

        # Build placeholder map
        placeholders = {
            "site_name": contract.get("site_name", ""),
            "pi_name": contract.get("pi_name", ""),
            "start_date": contract.get("original_start_date", ""),
            "expiry_date": new_expiry_date,
            "sponsor_signatory": "Sponsor Representative",
            "signature_date": datetime.now().strftime("%Y-%m-%d"),
            "template_version": ct_config["template"]["version"],
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "contract_type": contract_type,
            "therapeutic_area": therapeutic_area,
            "phase": phase,
        }

        # Add SOW-specific placeholders
        if contract_type == "SOW":
            placeholders["vendor_name"] = contract.get("site_name", "")
            placeholders["project_title"] = f"{therapeutic_area} {phase} Study"
            placeholders["budget_amount"] = str(contract.get("budget_amount", "TBD"))
            placeholders["deliverables"] = contract.get("deliverables", "As defined in protocol")

        # Replace placeholders in paragraphs
        for paragraph in doc.paragraphs:
            for key, value in placeholders.items():
                placeholder = f"{{{{{key}}}}}"
                if placeholder in paragraph.text:
                    paragraph.text = paragraph.text.replace(placeholder, str(value))

        # Replace placeholders in tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for key, value in placeholders.items():
                        placeholder = f"{{{{{key}}}}}"
                        if placeholder in cell.text:
                            cell.text = cell.text.replace(placeholder, str(value))

        # Save output
        output_dir = Path("generated_contracts")
        output_dir.mkdir(exist_ok=True)

        renewal_id = f"REN-{datetime.now().strftime('%Y%m%d')}-{contract['contract_id'].split('-')[-1]}"
        output_path = output_dir / f"{renewal_id}_{contract_type}_{therapeutic_area}.docx"
        doc.save(output_path)

        return str(output_path)