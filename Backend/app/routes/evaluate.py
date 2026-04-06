from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import ValidationError

from app.models.evaluation import EvaluationResponse, MultiEvaluationResponse, ComparisonResult
from app.services.feature_engine import FeatureEngine
from app.services.ingestion import IngestionService
from app.services.insight_engine import InsightEngine
from app.services.parser import ParserService
from app.services.scoring_engine import ScoringEngine
from app.services.timeline_engine import TimelineEngine
from app.services.pattern_engine import PatternEngine

router = APIRouter(tags=["evaluation"])

ingestion_service = IngestionService()
parser_service = ParserService()
feature_engine = FeatureEngine()
scoring_engine = ScoringEngine()
insight_engine = InsightEngine()
timeline_engine = TimelineEngine()
pattern_engine = PatternEngine()


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/evaluate", response_model=EvaluationResponse)
async def evaluate_transcript(file: UploadFile = File(...)) -> EvaluationResponse:
    try:
        with open("C:/Users/VH0000547/Downloads/AI_WORK/error.log", "a") as f:
            f.write(f"evaluate_transcript called with filename: {file.filename}\n")
    except Exception:
        pass

    try:
        transcript = await ingestion_service.ingest_json_upload(file)
        parsed_transcript = parser_service.parse_transcript(transcript)
        
        # Generate context summary and insights in parallel for better performance
        context_summary_task = insight_engine.generate_context_summary(parsed_transcript)
        
        features = feature_engine.extract_features(parsed_transcript)
        scores = scoring_engine.compute_scores(features)
        timeline = timeline_engine.generate_timeline(parsed_transcript)
        
        # Pattern detection and prompt quality analysis
        workflow_pattern = pattern_engine.detect_pattern(parsed_transcript, features, scores.overall_score)
        prompt_quality = pattern_engine.analyze_prompt_quality(parsed_transcript)
        
        # Wait for both context summary and insights
        context_summary = await context_summary_task
        insight = await insight_engine.generate_insight(features, scores, parsed_transcript)
        
        return EvaluationResponse(
            session_id=transcript.session_id,
            source=transcript.source,
            context_summary=context_summary,
            features=features,
            scores=scores,
            insights=insight,
            timeline=timeline,
            workflow_pattern=workflow_pattern,
            prompt_quality=prompt_quality,
        )
    except (ValueError, ValidationError) as exc:
        with open("c:/Users/VH0000547/Downloads/AI_WORK/backend/error.log", "a") as f:
            f.write(f"Validation error: {exc}\n")
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        with open("c:/Users/VH0000547/Downloads/AI_WORK/backend/error.log", "a") as f:
            f.write(f"Unexpected error: {exc}\n")
            import traceback
            traceback.print_exc(file=f)
        raise HTTPException(status_code=500, detail=f"Unexpected evaluation error: {exc}") from exc


@router.post("/compare", response_model=MultiEvaluationResponse)
async def compare_transcripts(files: list[UploadFile] = File(...)) -> MultiEvaluationResponse:
    if not files:
        raise HTTPException(status_code=400, detail="At least one transcript file is required.")
    
    evaluations = []
    for file in files:
        if not file.filename.lower().endswith(".json"):
            continue
        try:
            transcript = await ingestion_service.ingest_json_upload(file)
            parsed_transcript = parser_service.parse_transcript(transcript)
            
            # Parallel processing
            context_summary_task = insight_engine.generate_context_summary(parsed_transcript)
            features = feature_engine.extract_features(parsed_transcript)
            scores = scoring_engine.compute_scores(features)
            timeline = timeline_engine.generate_timeline(parsed_transcript)
            
            # Pattern detection and prompt quality
            workflow_pattern = pattern_engine.detect_pattern(parsed_transcript, features, scores.overall_score)
            prompt_quality = pattern_engine.analyze_prompt_quality(parsed_transcript)
            
            context_summary = await context_summary_task
            insight = await insight_engine.generate_insight(features, scores, parsed_transcript)
            
            evaluations.append(EvaluationResponse(
                session_id=transcript.session_id,
                source=transcript.source,
                context_summary=context_summary,
                features=features,
                scores=scores,
                insights=insight,
                timeline=timeline,
                workflow_pattern=workflow_pattern,
                prompt_quality=prompt_quality,
            ))
        except Exception:
            # Skip invalid files but collect others
            continue

    if not evaluations:
        raise HTTPException(status_code=400, detail="No valid JSON transcripts were provided.")

    comparison = _compute_comparison(evaluations)
    return MultiEvaluationResponse(evaluations=evaluations, comparison=comparison)


def _compute_comparison(evaluations: list[EvaluationResponse]) -> ComparisonResult:
    if not evaluations:
        return ComparisonResult(
            average_clarity=0, average_efficiency=0, average_validation=0, 
            average_overall=0, trend_notes=["No data"], best_session_id="N/A"
        )
    
    avg_clarity = sum(e.scores.clarity_score for e in evaluations) / len(evaluations)
    avg_efficiency = sum(e.scores.efficiency_score for e in evaluations) / len(evaluations)
    avg_validation = sum(e.scores.validation_score for e in evaluations) / len(evaluations)
    avg_overall = sum(e.scores.overall_score for e in evaluations) / len(evaluations)
    
    best_eval = max(evaluations, key=lambda e: e.scores.overall_score)
    worst_eval = min(evaluations, key=lambda e: e.scores.overall_score)
    
    notes = []
    if len(evaluations) > 1:
        notes.append(f"Analyzed {len(evaluations)} sessions with {sum(e.features.num_turns for e in evaluations)} total interactions.")
        
        # Overall quality assessment
        if avg_overall >= 8.0:
            notes.append("🌟 Consistently high workflow quality across all sessions!")
        elif avg_overall >= 7.0:
            notes.append("✅ Good workflow quality with room for optimization.")
        elif avg_overall >= 6.0:
            notes.append("⚠️ Moderate workflow quality - focus on key improvement areas.")
        else:
            notes.append("📈 Significant opportunity for workflow improvement.")
        
        # Trend analysis
        if len(evaluations) >= 3:
            scores = [e.scores.overall_score for e in evaluations]
            first_half_avg = sum(scores[:len(scores)//2]) / (len(scores)//2)
            second_half_avg = sum(scores[len(scores)//2:]) / (len(scores) - len(scores)//2)
            
            if second_half_avg > first_half_avg + 0.5:
                notes.append(f"📈 Improving trend: +{(second_half_avg - first_half_avg):.1f} points in recent sessions.")
            elif second_half_avg < first_half_avg - 0.5:
                notes.append(f"📉 Declining trend: -{(first_half_avg - second_half_avg):.1f} points in recent sessions.")
            else:
                notes.append("➡️ Stable performance across sessions.")
        
        # Best dimension
        clarity_scores = [e.scores.clarity_score for e in evaluations]
        efficiency_scores = [e.scores.efficiency_score for e in evaluations]
        validation_scores = [e.scores.validation_score for e in evaluations]
        
        best_dimension = max([
            ("Clarity", sum(clarity_scores) / len(clarity_scores)),
            ("Efficiency", sum(efficiency_scores) / len(efficiency_scores)),
            ("Validation", sum(validation_scores) / len(validation_scores))
        ], key=lambda x: x[1])
        
        worst_dimension = min([
            ("Clarity", sum(clarity_scores) / len(clarity_scores)),
            ("Efficiency", sum(efficiency_scores) / len(efficiency_scores)),
            ("Validation", sum(validation_scores) / len(validation_scores))
        ], key=lambda x: x[1])
        
        notes.append(f"💪 Strongest area: {best_dimension[0]} ({best_dimension[1]:.1f}/10)")
        notes.append(f"🎯 Focus area: {worst_dimension[0]} ({worst_dimension[1]:.1f}/10)")
        
        # Pattern consistency
        patterns = [e.workflow_pattern['pattern_name'] for e in evaluations]
        most_common_pattern = max(set(patterns), key=patterns.count)
        pattern_consistency = patterns.count(most_common_pattern) / len(patterns)
        
        if pattern_consistency >= 0.7:
            notes.append(f"🎯 Consistent workflow pattern: {most_common_pattern} ({int(pattern_consistency*100)}% of sessions)")
        else:
            notes.append(f"🔄 Varied workflow patterns - most common: {most_common_pattern}")
        
        # Improvement delta
        improvement = best_eval.scores.overall_score - worst_eval.scores.overall_score
        if improvement >= 2.0:
            notes.append(f"📊 Wide performance range: {improvement:.1f} points between best and worst sessions.")
        
    return ComparisonResult(
        average_clarity=round(avg_clarity, 2),
        average_efficiency=round(avg_efficiency, 2),
        average_validation=round(avg_validation, 2),
        average_overall=round(avg_overall, 2),
        trend_notes=notes,
        best_session_id=best_eval.session_id
    )
