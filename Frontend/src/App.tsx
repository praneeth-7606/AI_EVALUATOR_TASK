import { useState, useCallback, useRef } from 'react';
import axios from 'axios';
import { UploadCloud, FileJson, Loader2, Sparkles, AlertCircle, ArrowUpRight, CheckCircle2, TrendingUp, Clock, Zap, Brain, BarChart3, CheckCircle } from 'lucide-react';
import { RadialBarChart, RadialBar, ResponsiveContainer, Tooltip, BarChart, Bar, XAxis, YAxis, CartesianGrid, Cell } from 'recharts';

function ScoreGauge({ data, title }: { data: any, title: string }) {
  return (
    <div className="glass-panel" style={{ height: '300px', display: 'flex', flexDirection: 'column' }}>
      <h3 style={{ marginBottom: '1rem', color: 'var(--text-primary)', fontSize: '1.1rem' }}>{title}</h3>
      <div style={{ flex: 1, width: '100%', height: '100%' }}>
        <ResponsiveContainer width="100%" height="100%">
          <RadialBarChart
            cx="50%" cy="50%" innerRadius="30%" outerRadius="100%"
            barSize={15} data={data} startAngle={180} endAngle={0}
          >
            <RadialBar background dataKey="score" cornerRadius={10} />
            <Tooltip
              contentStyle={{ background: 'var(--panel-bg)', borderColor: 'var(--panel-border)', borderRadius: '8px' }}
              itemStyle={{ color: 'var(--text-primary)' }}
            />
          </RadialBarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

interface ProcessingStage {
  id: number;
  name: string;
  description: string;
  icon: any;
  status: 'pending' | 'active' | 'complete';
  progress: number;
}

function App() {
  const [files, setFiles] = useState<File[]>([]);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [currentStage, setCurrentStage] = useState(0);
  const [stages, setStages] = useState<ProcessingStage[]>([
    { id: 1, name: 'Ingestion', description: 'Reading and parsing transcript...', icon: FileJson, status: 'pending', progress: 0 },
    { id: 2, name: 'Analysis', description: 'Extracting workflow features...', icon: BarChart3, status: 'pending', progress: 0 },
    { id: 3, name: 'Scoring', description: 'Calculating confidence scores...', icon: Zap, status: 'pending', progress: 0 },
    { id: 4, name: 'AI Insights', description: 'Generating insights with Gemini...', icon: Brain, status: 'pending', progress: 0 },
    { id: 5, name: 'Complete', description: 'Finalizing results...', icon: CheckCircle, status: 'pending', progress: 0 },
  ]);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const updateStage = (stageIndex: number, status: 'pending' | 'active' | 'complete', progress: number = 0) => {
    setStages(prev => prev.map((stage, idx) => 
      idx === stageIndex ? { ...stage, status, progress } : stage
    ));
  };

  const simulateProgress = async (stageIndex: number, duration: number) => {
    const steps = 20;
    const interval = duration / steps;
    
    for (let i = 0; i <= steps; i++) {
      await new Promise(resolve => setTimeout(resolve, interval));
      const progress = (i / steps) * 100;
      updateStage(stageIndex, 'active', progress);
    }
    updateStage(stageIndex, 'complete', 100);
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      setFiles(Array.from(e.target.files));
      setError(null);
    }
  };

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      setFiles(Array.from(e.dataTransfer.files).filter(f => f.name.endsWith('.json')));
      setError(null);
    }
  }, []);

  const handleProcess = async () => {
    if (files.length === 0) return;
    setLoading(true);
    setError(null);
    setCurrentStage(0);
    
    // Reset all stages
    setStages(prev => prev.map(stage => ({ ...stage, status: 'pending' as const, progress: 0 })));

    try {
      const formData = new FormData();
      
      if (files.length === 1) {
        formData.append('file', files[0]);
        
        // Stage 1: Ingestion
        setCurrentStage(0);
        updateStage(0, 'active', 0);
        await simulateProgress(0, 800);
        
        // Stage 2: Analysis
        setCurrentStage(1);
        updateStage(1, 'active', 0);
        await simulateProgress(1, 1000);
        
        // Stage 3: Scoring
        setCurrentStage(2);
        updateStage(2, 'active', 0);
        await simulateProgress(2, 800);
        
        // Stage 4: AI Insights (actual API call)
        setCurrentStage(3);
        updateStage(3, 'active', 0);
        const progressInterval = setInterval(() => {
          setStages(prev => {
            const current = prev[3];
            if (current.progress < 90) {
              return prev.map((stage, idx) => 
                idx === 3 ? { ...stage, progress: Math.min(current.progress + 5, 90) } : stage
              );
            }
            return prev;
          });
        }, 200);
        
        const { data } = await axios.post('http://localhost:8001/evaluate', formData);
        
        clearInterval(progressInterval);
        updateStage(3, 'complete', 100);
        
        // Stage 5: Complete
        setCurrentStage(4);
        updateStage(4, 'active', 0);
        await simulateProgress(4, 500);
        
        setResult({ type: 'single', data });
      } else {
        files.forEach(f => formData.append('files', f));
        
        // Similar flow for multiple files
        setCurrentStage(0);
        updateStage(0, 'active', 0);
        await simulateProgress(0, 800);
        
        setCurrentStage(1);
        updateStage(1, 'active', 0);
        await simulateProgress(1, 1000);
        
        setCurrentStage(2);
        updateStage(2, 'active', 0);
        await simulateProgress(2, 800);
        
        setCurrentStage(3);
        updateStage(3, 'active', 0);
        const progressInterval = setInterval(() => {
          setStages(prev => {
            const current = prev[3];
            if (current.progress < 90) {
              return prev.map((stage, idx) => 
                idx === 3 ? { ...stage, progress: Math.min(current.progress + 5, 90) } : stage
              );
            }
            return prev;
          });
        }, 200);
        
        const { data } = await axios.post('http://localhost:8001/compare', formData);
        
        clearInterval(progressInterval);
        updateStage(3, 'complete', 100);
        
        setCurrentStage(4);
        updateStage(4, 'active', 0);
        await simulateProgress(4, 500);
        
        setResult({ type: 'multi', data });
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || "An error occurred while evaluating.");
    } finally {
      setLoading(false);
    }
  };

  const getScoreColor = (value: number) => {
    if (value >= 8) return 'excellent';
    if (value >= 6) return 'good';
    if (value >= 4) return 'average';
    return 'poor';
  };

  const getConfidenceColor = (value: number) => {
    if (value >= 0.8) return '#10b981';
    if (value >= 0.6) return '#f59e0b';
    return '#ef4444';
  };

  const getConfidenceLabel = (value: number) => {
    if (value >= 0.8) return 'High';
    if (value >= 0.6) return 'Medium';
    return 'Low';
  };

  const getPhaseColor = (phase: string) => {
    const colors: any = {
      'planning': '#3b82f6',
      'implementation': '#10b981',
      'debugging': '#ef4444',
      'unknown': '#6b7280'
    };
    return colors[phase] || colors.unknown;
  };

  const renderSingleEvaluation = () => {
    const { scores, insights, session_id, context_summary, timeline } = result.data;

    const chartData = [
      { name: 'Validation', score: scores.validation_score, fill: '#ef4444' },
      { name: 'Clarity', score: scores.clarity_score, fill: '#f59e0b' },
      { name: 'Efficiency', score: scores.efficiency_score, fill: '#10b981' },
      { name: 'Overall', score: scores.overall_score, fill: '#3b82f6' }
    ];

    const timelineData = timeline?.map((phase: any) => ({
      name: phase.phase.charAt(0).toUpperCase() + phase.phase.slice(1),
      percentage: phase.duration_percent,
      interactions: phase.interaction_count,
      fill: getPhaseColor(phase.phase)
    })) || [];

    return (
      <div className="dashboard-grid">
        <div style={{ gridColumn: 'span 12' }} className="glass-panel">
          <h2 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <Sparkles size={20} color="var(--accent-color)" />
            Evaluation Complete
          </h2>
          <p style={{ color: 'var(--text-secondary)', marginTop: '0.5rem' }}>Session ID: {session_id}</p>
          
          <div style={{ marginTop: '1rem', display: 'inline-flex', alignItems: 'center', gap: '0.5rem', padding: '0.5rem 1rem', background: 'rgba(59, 130, 246, 0.1)', borderRadius: '8px', border: '1px solid rgba(59, 130, 246, 0.3)' }}>
            <TrendingUp size={16} color={getConfidenceColor(scores.overall_confidence.value)} />
            <span style={{ fontSize: '0.9rem', color: 'var(--text-primary)' }}>
              Overall Confidence: <strong style={{ color: getConfidenceColor(scores.overall_confidence.value) }}>
                {getConfidenceLabel(scores.overall_confidence.value)} ({(scores.overall_confidence.value * 100).toFixed(0)}%)
              </strong>
            </span>
            <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginLeft: '0.5rem' }}>
              Data Quality: {scores.overall_confidence.data_quality}
            </span>
          </div>
        </div>

        <div style={{ gridColumn: 'span 12' }} className="glass-panel">
          <h3 style={{ marginBottom: '1rem', color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <FileJson size={18} color="var(--accent-color)" />
            Conversation Context
          </h3>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem', marginTop: '1rem' }}>
            <div>
              <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '0.3rem' }}>User Goal</div>
              <div style={{ color: 'var(--text-primary)', fontSize: '0.95rem' }}>{context_summary.user_goal}</div>
            </div>
            <div>
              <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '0.3rem' }}>Main Topic</div>
              <div style={{ color: 'var(--text-primary)', fontSize: '0.95rem', fontWeight: '600' }}>{context_summary.main_topic}</div>
            </div>
            <div>
              <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '0.3rem' }}>Outcome</div>
              <div style={{ color: 'var(--text-primary)', fontSize: '0.95rem' }}>{context_summary.outcome}</div>
            </div>
            <div>
              <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '0.3rem' }}>Key Activities</div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem', marginTop: '0.3rem' }}>
                {context_summary.key_activities.map((activity: string, i: number) => (
                  <span key={i} style={{ 
                    background: 'rgba(59, 130, 246, 0.15)', 
                    padding: '0.25rem 0.6rem', 
                    borderRadius: '4px', 
                    fontSize: '0.8rem',
                    color: 'var(--accent-color)',
                    border: '1px solid rgba(59, 130, 246, 0.3)'
                  }}>
                    {activity}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>

        {timeline && timeline.length > 0 && (
          <div style={{ gridColumn: 'span 12' }} className="glass-panel">
            <h3 style={{ marginBottom: '1rem', color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Clock size={18} color="var(--accent-color)" />
              Workflow Timeline
            </h3>
            <div style={{ height: '200px', marginTop: '1rem' }}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={timelineData} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                  <XAxis type="number" stroke="var(--text-secondary)" />
                  <YAxis dataKey="name" type="category" stroke="var(--text-secondary)" />
                  <Tooltip 
                    contentStyle={{ background: 'var(--panel-bg)', borderColor: 'var(--panel-border)', borderRadius: '8px' }}
                    itemStyle={{ color: 'var(--text-primary)' }}
                  />
                  <Bar dataKey="percentage" radius={[0, 8, 8, 0]}>
                    {timelineData.map((entry: any, index: number) => (
                      <Cell key={`cell-${index}`} fill={entry.fill} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div style={{ display: 'flex', gap: '2rem', marginTop: '1rem', flexWrap: 'wrap' }}>
              {timeline.map((phase: any, i: number) => (
                <div key={i} style={{ flex: '1', minWidth: '150px' }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.3rem' }}>
                    <div style={{ width: '12px', height: '12px', borderRadius: '3px', background: getPhaseColor(phase.phase) }}></div>
                    <span style={{ fontSize: '0.9rem', fontWeight: '600', color: 'var(--text-primary)' }}>
                      {phase.phase.charAt(0).toUpperCase() + phase.phase.slice(1)}
                    </span>
                  </div>
                  <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginLeft: '1.7rem' }}>
                    {phase.interaction_count} interactions ({phase.duration_percent}%)
                  </div>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginLeft: '1.7rem' }}>
                    Confidence: {(phase.confidence * 100).toFixed(0)}%
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Workflow Pattern Section */}
        {result.data.workflow_pattern && (
          <div style={{ gridColumn: 'span 12' }} className="glass-panel">
            <h3 style={{ marginBottom: '1rem', color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <Sparkles size={18} color="var(--accent-color)" />
              Workflow Pattern
            </h3>
            <div style={{ display: 'flex', alignItems: 'start', gap: '1.5rem' }}>
              <div style={{ flex: 1 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '1rem' }}>
                  <div style={{ 
                    padding: '0.75rem 1.25rem', 
                    background: result.data.workflow_pattern.is_anti_pattern ? 'rgba(239, 68, 68, 0.15)' : 'rgba(59, 130, 246, 0.15)', 
                    borderRadius: '8px',
                    border: `2px solid ${result.data.workflow_pattern.is_anti_pattern ? '#ef4444' : '#3b82f6'}`
                  }}>
                    <div style={{ fontSize: '1.1rem', fontWeight: '700', color: 'var(--text-primary)' }}>
                      {result.data.workflow_pattern.pattern_name}
                    </div>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: '0.2rem' }}>
                      Confidence: {(result.data.workflow_pattern.confidence * 100).toFixed(0)}% | 
                      Effectiveness: {result.data.workflow_pattern.effectiveness.toFixed(1)}/10
                    </div>
                  </div>
                  {result.data.workflow_pattern.is_anti_pattern && (
                    <div style={{ padding: '0.4rem 0.8rem', background: 'rgba(239, 68, 68, 0.2)', borderRadius: '6px', fontSize: '0.85rem', color: '#ef4444', fontWeight: '600' }}>
                      ⚠️ Anti-Pattern
                    </div>
                  )}
                </div>
                <div style={{ marginBottom: '1rem' }}>
                  <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '0.5rem', fontWeight: '600' }}>Description</div>
                  <div style={{ color: 'var(--text-primary)', fontSize: '0.95rem', lineHeight: '1.6' }}>
                    {result.data.workflow_pattern.description}
                  </div>
                </div>
                <div>
                  <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '0.5rem', fontWeight: '600' }}>💡 Recommendation</div>
                  <div style={{ color: 'var(--text-primary)', fontSize: '0.95rem', lineHeight: '1.6', padding: '0.75rem', background: 'rgba(59, 130, 246, 0.1)', borderRadius: '6px', borderLeft: '3px solid #3b82f6' }}>
                    {result.data.workflow_pattern.recommendation}
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Prompt Quality Section */}
        {result.data.prompt_quality && (
          <div style={{ gridColumn: 'span 12' }} className="glass-panel">
            <h3 style={{ marginBottom: '1rem', color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <FileJson size={18} color="var(--accent-color)" />
              Prompt Quality Analysis
            </h3>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '1.5rem', marginBottom: '1.5rem' }}>
              <div>
                <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '0.3rem' }}>Average Length</div>
                <div style={{ fontSize: '1.5rem', fontWeight: '700', color: 'var(--text-primary)' }}>
                  {result.data.prompt_quality.average_length} words
                </div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '0.2rem' }}>
                  {result.data.prompt_quality.average_length < 10 ? '⚠️ Too short' : 
                   result.data.prompt_quality.average_length > 60 ? '⚠️ Too long' : 
                   '✅ Good length'}
                </div>
              </div>
              <div>
                <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '0.3rem' }}>Specificity Score</div>
                <div style={{ fontSize: '1.5rem', fontWeight: '700', color: getScoreColor(result.data.prompt_quality.specificity_score) === 'excellent' ? '#10b981' : getScoreColor(result.data.prompt_quality.specificity_score) === 'good' ? '#f59e0b' : '#ef4444' }}>
                  {result.data.prompt_quality.specificity_score.toFixed(1)}/10
                </div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '0.2rem' }}>
                  {result.data.prompt_quality.specificity_score >= 7 ? '✅ Highly specific' : 
                   result.data.prompt_quality.specificity_score >= 5 ? '⚠️ Moderately specific' : 
                   '❌ Too vague'}
                </div>
              </div>
              <div>
                <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '0.3rem' }}>Quality Rating</div>
                <div style={{ fontSize: '1.5rem', fontWeight: '700', color: 'var(--text-primary)' }}>
                  {result.data.prompt_quality.specificity_score >= 7 && result.data.prompt_quality.average_length >= 15 && result.data.prompt_quality.average_length <= 50 ? 'Excellent' :
                   result.data.prompt_quality.specificity_score >= 5 ? 'Good' : 'Needs Work'}
                </div>
              </div>
            </div>
            <div style={{ marginBottom: '1rem' }}>
              <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '0.5rem', fontWeight: '600' }}>Best Prompt Example</div>
              <div style={{ padding: '0.75rem', background: 'rgba(16, 185, 129, 0.1)', borderRadius: '6px', fontSize: '0.9rem', color: 'var(--text-primary)', fontStyle: 'italic', borderLeft: '3px solid #10b981' }}>
                "{result.data.prompt_quality.best_prompt}"
              </div>
            </div>
            <div>
              <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '0.5rem', fontWeight: '600' }}>💡 Improvement Suggestion</div>
              <div style={{ padding: '0.75rem', background: 'rgba(59, 130, 246, 0.1)', borderRadius: '6px', fontSize: '0.95rem', color: 'var(--text-primary)', lineHeight: '1.6' }}>
                {result.data.prompt_quality.improvement_suggestion}
              </div>
            </div>
          </div>
        )}

        <div className="metric-card glass-panel">
          <div className="metric-title">Overall Score</div>
          <div className={`metric-value ${getScoreColor(scores.overall_score)}`}>
            {scores.overall_score.toFixed(1)}<span style={{ fontSize: '1rem', color: 'var(--text-secondary)' }}>/10</span>
          </div>
          <div style={{ marginTop: '0.5rem', fontSize: '0.75rem', color: getConfidenceColor(scores.overall_confidence.value) }}>
            {getConfidenceLabel(scores.overall_confidence.value)} confidence
          </div>
        </div>
        <div className="metric-card glass-panel">
          <div className="metric-title">Clarity</div>
          <div className={`metric-value ${getScoreColor(scores.clarity_score)}`}>{scores.clarity_score.toFixed(1)}</div>
          <div style={{ marginTop: '0.5rem', fontSize: '0.75rem', color: getConfidenceColor(scores.clarity_confidence.value) }}>
            {getConfidenceLabel(scores.clarity_confidence.value)} confidence
          </div>
        </div>
        <div className="metric-card glass-panel">
          <div className="metric-title">Efficiency</div>
          <div className={`metric-value ${getScoreColor(scores.efficiency_score)}`}>{scores.efficiency_score.toFixed(1)}</div>
          <div style={{ marginTop: '0.5rem', fontSize: '0.75rem', color: getConfidenceColor(scores.efficiency_confidence.value) }}>
            {getConfidenceLabel(scores.efficiency_confidence.value)} confidence
          </div>
        </div>
        <div className="metric-card glass-panel">
          <div className="metric-title">Validation</div>
          <div className={`metric-value ${getScoreColor(scores.validation_score)}`}>{scores.validation_score.toFixed(1)}</div>
          <div style={{ marginTop: '0.5rem', fontSize: '0.75rem', color: getConfidenceColor(scores.validation_confidence.value) }}>
            {getConfidenceLabel(scores.validation_confidence.value)} confidence
          </div>
        </div>

        <div className="insights-section glass-panel">
          <h3 style={{ marginBottom: '1.5rem', color: 'var(--text-primary)' }}>Qualitative Insights</h3>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '2rem' }}>
            <div>
              <h4 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--success-color)' }}>
                <CheckCircle2 size={16} /> Strengths
              </h4>
              <ul className="insight-list strengths">
                {insights.strengths.map((s: string, i: number) => <li key={i}>{s}</li>)}
              </ul>
            </div>

            <div>
              <h4 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--danger-color)' }}>
                <AlertCircle size={16} /> Weaknesses
              </h4>
              <ul className="insight-list weaknesses">
                {insights.weaknesses.map((w: string, i: number) => <li key={i}>{w}</li>)}
              </ul>
            </div>

            <div style={{ gridColumn: 'span 2' }}>
              <h4 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--warning-color)' }}>
                <ArrowUpRight size={16} /> Improvements
              </h4>
              <ul className="insight-list improvements">
                {insights.improvements.map((imp: string, i: number) => <li key={i}>{imp}</li>)}
              </ul>
            </div>
          </div>
        </div>

        <div className="chart-section">
          <ScoreGauge data={chartData} title="Score Distribution" />
        </div>
      </div>
    );
  };

  return (
    <div className="app-container">
      <header className="header">
        <h1>AI Workflow Evaluator</h1>
        <p>Analyze your engineering workflow transcripts for clarity, efficiency, and rigor.</p>
      </header>

      {!result && (
        <main style={{ maxWidth: '800px', margin: '0 auto', width: '100%' }}>
          <div
            className="dropzone"
            onDragOver={(e) => e.preventDefault()}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
          >
            <UploadCloud className="upload-icon" />
            <input
              type="file"
              multiple
              accept=".json"
              style={{ display: 'none' }}
              ref={fileInputRef}
              onChange={handleFileChange}
            />
            {files.length > 0 ? (
              <div>
                <p style={{ color: 'var(--text-primary)', fontWeight: '600' }}>{files.length} file(s) selected</p>
                <div style={{ marginTop: '1rem', display: 'flex', flexWrap: 'wrap', gap: '0.5rem', justifyContent: 'center' }}>
                  {files.map(f => (
                    <span key={f.name} style={{ background: 'rgba(59, 130, 246, 0.2)', padding: '0.2rem 0.6rem', borderRadius: '4px', fontSize: '0.8rem', color: 'var(--accent-color)' }}>
                      <FileJson size={12} style={{ display: 'inline', marginRight: '4px' }} />{f.name}
                    </span>
                  ))}
                </div>
              </div>
            ) : (
              <div>
                <p style={{ fontSize: '1.2rem', marginBottom: '0.5rem', color: 'var(--text-primary)' }}>Click to upload or drag & drop</p>
                <p>Supports OpenAI ChatGPT exports and standard JSON transcripts.</p>
              </div>
            )}
          </div>

          {error && (
            <div style={{ marginTop: '1.5rem', padding: '1rem', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid var(--danger-color)', borderRadius: '8px', color: '#fca5a5' }}>
              <AlertCircle size={16} style={{ display: 'inline', marginRight: '0.5rem' }} />
              {error}
            </div>
          )}

          {/* Dynamic Processing Stages */}
          {loading && (
            <div style={{ marginTop: '2rem', padding: '2rem', background: 'linear-gradient(135deg, rgba(59, 130, 246, 0.1) 0%, rgba(139, 92, 246, 0.1) 100%)', border: '1px solid rgba(59, 130, 246, 0.3)', borderRadius: '16px', boxShadow: '0 8px 32px rgba(0,0,0,0.3)' }}>
              <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
                <h2 style={{ fontSize: '1.5rem', color: 'var(--text-primary)', marginBottom: '0.5rem', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.75rem' }}>
                  <Sparkles size={24} color="var(--accent-color)" className="animate-pulse" />
                  Analyzing Your Workflow
                </h2>
                <p style={{ color: 'var(--text-secondary)', fontSize: '0.95rem' }}>
                  Processing {files.length} transcript{files.length > 1 ? 's' : ''} with AI-powered insights
                </p>
              </div>

              {/* Progress Stages */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
                {stages.map((stage) => {
                  const Icon = stage.icon;
                  const isActive = stage.status === 'active';
                  const isComplete = stage.status === 'complete';
                  const isPending = stage.status === 'pending';
                  
                  return (
                    <div 
                      key={stage.id}
                      style={{ 
                        display: 'flex', 
                        alignItems: 'center', 
                        gap: '1.5rem',
                        padding: '1.25rem',
                        background: isActive ? 'rgba(59, 130, 246, 0.15)' : isComplete ? 'rgba(16, 185, 129, 0.1)' : 'rgba(255,255,255,0.03)',
                        borderRadius: '12px',
                        border: `2px solid ${isActive ? '#3b82f6' : isComplete ? '#10b981' : 'rgba(255,255,255,0.1)'}`,
                        transition: 'all 0.3s ease',
                        transform: isActive ? 'scale(1.02)' : 'scale(1)',
                        opacity: isPending ? 0.5 : 1
                      }}
                    >
                      {/* Icon */}
                      <div style={{ 
                        width: '56px', 
                        height: '56px', 
                        borderRadius: '12px', 
                        background: isComplete ? 'linear-gradient(135deg, #10b981 0%, #059669 100%)' : isActive ? 'linear-gradient(135deg, #3b82f6 0%, #2563eb 100%)' : 'rgba(255,255,255,0.05)',
                        display: 'flex', 
                        alignItems: 'center', 
                        justifyContent: 'center',
                        flexShrink: 0,
                        boxShadow: isActive || isComplete ? '0 4px 16px rgba(59, 130, 246, 0.4)' : 'none',
                        animation: isActive ? 'pulse 2s infinite' : 'none'
                      }}>
                        {isComplete ? (
                          <CheckCircle size={28} color="#fff" />
                        ) : isActive ? (
                          <Icon size={28} color="#fff" className="animate-pulse" />
                        ) : (
                          <Icon size={28} color="rgba(255,255,255,0.3)" />
                        )}
                      </div>

                      {/* Content */}
                      <div style={{ flex: 1 }}>
                        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                          <h3 style={{ 
                            fontSize: '1.1rem', 
                            fontWeight: '600', 
                            color: isActive || isComplete ? 'var(--text-primary)' : 'var(--text-secondary)',
                            margin: 0
                          }}>
                            {stage.name}
                          </h3>
                          {isActive && (
                            <span style={{ fontSize: '0.9rem', color: 'var(--accent-color)', fontWeight: '600' }}>
                              {Math.round(stage.progress)}%
                            </span>
                          )}
                          {isComplete && (
                            <span style={{ fontSize: '0.9rem', color: '#10b981', fontWeight: '600' }}>
                              ✓ Done
                            </span>
                          )}
                        </div>
                        <p style={{ 
                          fontSize: '0.9rem', 
                          color: 'var(--text-secondary)', 
                          margin: '0 0 0.75rem 0'
                        }}>
                          {stage.description}
                        </p>
                        
                        {/* Progress Bar */}
                        {(isActive || isComplete) && (
                          <div style={{ 
                            width: '100%', 
                            height: '6px', 
                            background: 'rgba(255,255,255,0.1)', 
                            borderRadius: '3px', 
                            overflow: 'hidden'
                          }}>
                            <div style={{ 
                              width: `${stage.progress}%`, 
                              height: '100%', 
                              background: isComplete ? 'linear-gradient(90deg, #10b981 0%, #059669 100%)' : 'linear-gradient(90deg, #3b82f6 0%, #8b5cf6 100%)',
                              transition: 'width 0.3s ease',
                              boxShadow: '0 0 10px rgba(59, 130, 246, 0.5)'
                            }} />
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* Overall Progress */}
              <div style={{ marginTop: '2rem', textAlign: 'center' }}>
                <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '0.5rem' }}>
                  Overall Progress
                </div>
                <div style={{ 
                  width: '100%', 
                  height: '8px', 
                  background: 'rgba(255,255,255,0.1)', 
                  borderRadius: '4px', 
                  overflow: 'hidden'
                }}>
                  <div style={{ 
                    width: `${((currentStage + 1) / stages.length) * 100}%`, 
                    height: '100%', 
                    background: 'linear-gradient(90deg, #3b82f6 0%, #8b5cf6 50%, #10b981 100%)',
                    transition: 'width 0.5s ease',
                    boxShadow: '0 0 15px rgba(59, 130, 246, 0.6)'
                  }} />
                </div>
              </div>
            </div>
          )}

          <div style={{ marginTop: '2rem', display: 'flex', justifyContent: 'center' }}>
            <button
              className="btn-primary"
              onClick={handleProcess}
              disabled={files.length === 0 || loading}
            >
              {loading ? (
                <><Loader2 className="animate-spin" size={18} /> Analyzing Workflow...</>
              ) : (
                <><Sparkles size={18} /> Evaluate {files.length > 1 ? 'Multiple Transcripts' : 'Transcript'}</>
              )}
            </button>
          </div>
        </main>
      )}

      {result && result.type === 'single' && renderSingleEvaluation()}

      {result && (
        <div style={{ textAlign: 'center', marginTop: '2rem' }}>
          <button className="btn-primary" style={{ background: 'transparent', border: '1px solid var(--panel-border)', display: 'inline-flex' }} onClick={() => { setResult(null); setFiles([]); }}>
            Evaluate Another Session
          </button>
        </div>
      )}

    </div>
  );
}

export default App;
