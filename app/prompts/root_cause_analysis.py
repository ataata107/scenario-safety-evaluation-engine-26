RESPONSE_SCHEMA_HINT = (
    '{"summary": string, "likely_root_cause": string, '
    '"contributing_factors": string[], "recommended_action": string}'
)


def build_root_cause_analysis_prompt(scenario_descriptions: list[str]) -> str:
    numbered_reports = "\n".join(
        f"{index}. {description}"
        for index, description in enumerate(scenario_descriptions, start=1)
    )
    return (
        "You are a safety engineer investigating a cluster of recurring incident reports "
        "from an autonomous driving system. The reports below were grouped together because "
        "they describe similar situations.\n\n"
        f"Incident reports:\n{numbered_reports}\n\n"
        "Identify the likely shared root cause and respond with a single JSON object "
        f"(no markdown fences, no commentary) matching this schema exactly:\n{RESPONSE_SCHEMA_HINT}"
    )
