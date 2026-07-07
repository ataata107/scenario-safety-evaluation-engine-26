from enum import StrEnum


class ScenarioCategory(StrEnum):
    PLANNER_DEVIATION = "planner_deviation"
    PERCEPTION_FAILURE = "perception_failure"
    DISENGAGEMENT = "disengagement"
    NEAR_MISS = "near_miss"
    OTHER = "other"


class ScenarioSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
