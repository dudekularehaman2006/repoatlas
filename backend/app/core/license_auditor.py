"""SPDX license classifier and ethical/non-plagiarism compliance notice builder."""

from __future__ import annotations

from app.models import LicenseAudit

_SPDX_PROFILES: dict[str, dict] = {
    "MIT": {
        "name": "MIT License",
        "category": "permissive",
        "permissions": ["Personal study", "Modification", "Distribution", "Commercial & private use"],
        "conditions": ["Include original copyright notice", "Include full MIT license text"],
        "limitations": ["Provided as-is without warranty", "Author is not liable for damages"],
        "notice": (
            "Permissive MIT license detected. You may study, adapt, or build upon this code, "
            "provided you retain the original author's copyright and license notice. Do not submit "
            "this repository unmodified as original academic work."
        ),
    },
    "Apache-2.0": {
        "name": "Apache License 2.0",
        "category": "permissive",
        "permissions": ["Personal study", "Modification", "Distribution", "Patent grant", "Commercial use"],
        "conditions": ["Include copyright & NOTICE file", "State significant changes made to files"],
        "limitations": ["No trademark rights granted", "No warranty or liability"],
        "notice": (
            "Apache-2.0 license detected. Reuse requires keeping attribution notices and clearly "
            "documenting any modified files."
        ),
    },
    "BSD-3-Clause": {
        "name": "BSD 3-Clause License",
        "category": "permissive",
        "permissions": ["Personal study", "Modification", "Distribution", "Commercial use"],
        "conditions": ["Retain copyright notice", "Do not use author/org name for endorsement"],
        "limitations": ["No warranty or liability"],
        "notice": (
            "BSD 3-Clause license detected. Retain copyright notices and do not imply endorsement "
            "by the original author or university/organization."
        ),
    },
    "BSD-2-Clause": {
        "name": "BSD 2-Clause License",
        "category": "permissive",
        "permissions": ["Personal study", "Modification", "Distribution", "Commercial use"],
        "conditions": ["Retain copyright notice and disclaimer"],
        "limitations": ["No warranty or liability"],
        "notice": "BSD 2-Clause license detected. Preserve original copyright and license text.",
    },
    "ISC": {
        "name": "ISC License",
        "category": "permissive",
        "permissions": ["Personal study", "Modification", "Distribution", "Commercial use"],
        "conditions": ["Include copyright and permission notice"],
        "limitations": ["No warranty or liability"],
        "notice": "ISC license detected. Preserve original copyright and permission notice.",
    },
    "GPL-3.0": {
        "name": "GNU General Public License v3.0",
        "category": "copyleft",
        "permissions": ["Personal study", "Modification", "Distribution", "Patent grant"],
        "conditions": [
            "Disclose source code",
            "Release derivative works under GPL-3.0",
            "Include copyright and state changes",
        ],
        "limitations": ["No warranty or liability", "Cannot incorporate into closed-source submissions"],
        "notice": (
            "Strong copyleft GPL-3.0 license detected. Any distributed derivative project using this "
            "code MUST also be released as open-source under GPL-3.0."
        ),
    },
    "GPL-2.0": {
        "name": "GNU General Public License v2.0",
        "category": "copyleft",
        "permissions": ["Personal study", "Modification", "Distribution"],
        "conditions": ["Disclose source code", "Release derivative works under GPL-2.0"],
        "limitations": ["No warranty or liability"],
        "notice": (
            "Copyleft GPL-2.0 license detected. Derivative distributions must remain open-source under GPL-2.0."
        ),
    },
}


def _infer_spdx_from_text(license_text: str) -> str | None:
    lower = license_text.lower()
    if "mit license" in lower or "permission is hereby granted, free of charge" in lower:
        return "MIT"
    if "apache license" in lower and "version 2.0" in lower:
        return "Apache-2.0"
    if "gnu general public license" in lower and "version 3" in lower:
        return "GPL-3.0"
    if "gnu general public license" in lower and "version 2" in lower:
        return "GPL-2.0"
    if "neither the name of" in lower and "redistributions of source code" in lower:
        return "BSD-3-Clause"
    return None


def audit_license(
    spdx_id: str | None,
    license_text: str | None,
    repo_full_name: str,
    commit_sha: str,
) -> LicenseAudit:
    """Build a structured ethical & legal compliance summary for a repository."""
    normalized = spdx_id if spdx_id and spdx_id != "NOASSERTION" else None
    if not normalized and license_text:
        normalized = _infer_spdx_from_text(license_text)

    if normalized and normalized in _SPDX_PROFILES:
        profile = _SPDX_PROFILES[normalized]
        return LicenseAudit(
            spdx_id=normalized,
            license_name=profile["name"],
            category=profile["category"],
            permissions=profile["permissions"],
            conditions=profile["conditions"],
            limitations=profile["limitations"],
            ethical_notice=(
                f"{profile['notice']} [Source: {repo_full_name} @ {commit_sha[:7]}]"
            ),
        )

    if normalized:
        return LicenseAudit(
            spdx_id=normalized,
            license_name=f"{normalized} License",
            category="custom",
            permissions=["Review full LICENSE file before reuse"],
            conditions=["Follow repository-specific license terms"],
            limitations=["Verify compatibility before redistributing"],
            ethical_notice=(
                f"Custom or less common license ({normalized}) detected for {repo_full_name} @ "
                f"{commit_sha[:7]}. Inspect the repository LICENSE file before reusing code."
            ),
        )

    return LicenseAudit(
        spdx_id="NONE",
        license_name="No License Detected (All Rights Reserved)",
        category="unlicensed",
        permissions=["Viewing public source code for personal study only"],
        conditions=["Obtain explicit written permission from the author before copying or reusing"],
        limitations=[
            "No redistribution permitted",
            "No derivative works permitted",
            "Do not copy into assignments, portfolios, or commercial projects",
        ],
        ethical_notice=(
            f"No open-source LICENSE file was found in {repo_full_name} @ {commit_sha[:7]}. "
            "Under default copyright law, all rights remain reserved by the author. Use this "
            "blueprint strictly for reading and architectural comprehension."
        ),
    )
