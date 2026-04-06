from pydantic import BaseModel, Field


class ConfidenceScore(BaseModel):
    value: float = Field(ge=0.0, le=1.0, description="Confidence level from 0 to 1")
    reasoning: str = Field(description="Explanation for confidence level")
    data_quality: str = Field(description="high, medium, or low")


class WorkflowFeatures(BaseModel):
    num_turns: int = Field(ge=0)
    avg_prompt_length: float = Field(ge=0)
    num_repeated_queries: int = Field(ge=0)
    num_clarifications: int = Field(ge=0)
    validation_present: bool
    debug_cycles: int = Field(ge=0)
    solution_found: bool
    validation_mentions: int = Field(ge=0)
    unresolved_mentions: int = Field(ge=0)


class WorkflowScores(BaseModel):
    clarity_score: float = Field(ge=0, le=10)
    clarity_confidence: ConfidenceScore
    efficiency_score: float = Field(ge=0, le=10)
    efficiency_confidence: ConfidenceScore
    validation_score: float = Field(ge=0, le=10)
    validation_confidence: ConfidenceScore
    overall_score: float = Field(ge=0, le=10)
    overall_confidence: ConfidenceScore
    scoring_notes: list[str]


class InsightResult(BaseModel):
    strengths: list[str]
    weaknesses: list[str]
    improvements: list[str]


class ContextSummary(BaseModel):
    user_goal: str
    main_topic: str
    outcome: str
    key_activities: list[str]


class PhaseBreakdown(BaseModel):
    """Timeline breakdown of workflow phases."""
    phase: str
    duration_percent: float
    interaction_count: int
    primary_intent: str
    confidence: float


class WorkflowPattern(BaseModel):
    """Detected workflow pattern."""
    pattern_name: str
    confidence: float
    effectiveness: float
    description: str
    recommendation: str
    is_anti_pattern: bool = False


class PromptQuality(BaseModel):
    """Prompt quality analysis."""
    average_length: float
    specificity_score: float
    best_prompt: str
    improvement_suggestion: str


class EvaluationResponse(BaseModel):
    session_id: str
    source: str
    context_summary: ContextSummary
    features: WorkflowFeatures
    scores: WorkflowScores
    insights: InsightResult
    timeline: list[PhaseBreakdown]  # Timeline data for visualization
    workflow_pattern: WorkflowPattern  # Detected workflow pattern
    prompt_quality: PromptQuality  # Prompt quality analysis


class ComparisonResult(BaseModel):
    average_clarity: float
    average_efficiency: float
    average_validation: float
    average_overall: float
    trend_notes: list[str]
    best_session_id: str


class MultiEvaluationResponse(BaseModel):
    evaluations: list[EvaluationResponse]
    comparison: ComparisonResult

