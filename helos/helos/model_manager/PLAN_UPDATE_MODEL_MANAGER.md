# Plan: Build Model Usage Reflection Loops into Standard Workflow Usage

## Overview
This plan outlines the implementation to build automatic model usage reflection loops into the standard workflow usage of Helos. The goal is to make model performance tracking, analysis, and optimization happen transparently as part of every workflow execution, without requiring explicit calls from Daimons or users.

## Current State Analysis
Based on the current implementation and previous plans:

### Strengths
- Model Manager already tracks basic usage statistics
- Event Stream provides a framework for automatic event processing
- Daimon-specific interfaces are being designed

### Gaps in Standard Workflow Reflection
1. **No automatic capture**: Model usage isn't automatically recorded in standard workflows
2. **Manual reflection required**: Users/Daimons must explicitly call recording functions
3. **Delayed feedback**: Performance insights aren't immediately available for workflow optimization
4. **Inconsistent tracking**: Different Daimons may track usage differently
5. **No workflow-level attribution**: Can't tie model performance to overall workflow outcomes

## Implementation Plan

### Phase 1: Automatic Usage Capture in Standard Workflows
**Goal**: Automatically capture model usage and performance metrics as part of every standard workflow execution.

#### Changes to `model_manager.py`:

1. **Enhance the model client wrapper** to automatically capture usage:
   ```python
   def get_model_client_config(self, model_endpoint: ModelEndpoint) -> Dict[str, Any]:
       """Get configuration for initializing a model client with automatic usage tracking"""
       config = {
           "model": model_endpoint.model_id,
           "provider": model_endpoint.provider.value
       }
   
       if model_endpoint.base_url:
           config["base_url"] = model_endpoint.base_url
   
       if model_endpoint.api_key_env:
           api_key = os.getenv(model_endpoint.api_key_env)
           if api_key:
               config["api_key"] = api_key
           else:
               logger.warning(f"API key not found in environment: {model_endpoint.api_key_env}")
               
       # Add usage tracking wrapper
       config["_usage_tracking"] = {
           "model_endpoint": model_endpoint,
           "track_usage": True,
           "workflow_id": self._get_current_workflow_id(),
           "daimon_context": self._get_current_daimon_context()
       }
   
       return config
   ```

2. **Create a usage tracking decorator/middleware**:
   ```python
   def track_model_usage(func):
       """Decorator to automatically track model usage and performance"""
       @wraps(func)
       def wrapper(*args, **kwargs):
           start_time = time.time()
           model_endpoint = None
           tokens_used = 0
           success = False
           error = None
           
           try:
               # Extract model endpoint from args/kwargs if present
               model_endpoint = self._extract_model_endpoint(args, kwargs)
               
               # Execute the function
               result = func(*args, **kwargs)
               success = True
               return result
               
           except Exception as e:
               error = str(e)
               raise
           finally:
               end_time = time.time()
               latency_ms = (end_time - start_time) * 1000
               
               # Extract usage metrics from result or context
               if model_endpoint and hasattr(result, 'usage'):
                   tokens_used = result.usage.total_tokens if result.usage else 0
               elif model_endpoint:
                   # Estimate tokens if not provided
                   tokens_used = self._estimate_tokens(args, kwargs)
   
               # Automatically record usage if we have a model endpoint
               if model_endpoint:
                   self._record_automatic_usage(
                       model_endpoint=model_endpoint,
                       success=success,
                       latency_ms=latency_ms,
                       tokens_used=tokens_used,
                       error=error,
                       workflow_context=self._get_workflow_context()
                   )
   
       return wrapper
   ```

3. **Modify model client initialization** to apply tracking:
   ```python
   def _initialize_tracked_model_client(self, model_endpoint: ModelEndpoint):
       """Initialize a model client with automatic usage tracking"""
       config = self.get_model_client_config(model_endpoint)
       
       # Remove tracking info from actual client config
       tracking_info = config.pop("_usage_tracking", None)
       
       # Initialize the actual client
       client = self._create_model_client(config)
   
       # Wrap client methods with usage tracking
       if tracking_info and tracking_info.get("track_usage"):
           client = self._wrap_client_with_usage_tracking(client, tracking_info)
   
       return client
   ```

### Phase 2: Workflow-Integrated Reflection and Learning
**Goal**: Automatically reflect on model usage and trigger learning as part of standard workflow completion.

#### Changes:

1. **Add workflow completion hooks** to the Event Stream:
   ```python
   def _handle_workflow_completed(self, event: Event):
       """Automatically trigger model reflection when a workflow completes"""
       workflow_id = event.payload.get("workflow_id")
       daimon_id = event.payload.get("daimon_id")
       success = event.payload.get("success", False)
       
       # Trigger model usage reflection for this workflow
       self._trigger_workflow_model_reflection(
           workflow_id=workflow_id,
           daimon_id=daimon_id,
           workflow_success=success
       )
   ```

2. **Implement automatic workflow model reflection**:
   ```python
   def _trigger_workflow_model_reflection(self, workflow_id: str, 
                                        daimon_id: str, 
                                        workflow_success: bool):
       """Automatically reflect on model usage within a completed workflow"""
       # Get all model usage for this workflow
       workflow_usage = self._get_workflow_model_usage(workflow_id, daimon_id)
       
       if not workflow_usage:
           return
       
       # Analyze the usage patterns
       reflection_insights = self._analyze_workflow_model_usage(
           workflow_usage=workflow_usage,
           workflow_success=workflow_success
       )
       
       # Generate optimization recommendations
       optimizations = self._generate_workflow_optimizations(
           workflow_id=workflow_id,
           daimon_id=daimon_id,
           usage_patterns=workflow_usage,
           insights=reflection_insights
       )
       
       # Apply automatic optimizations if confidence is high
       self._apply_high_confidence_optimizations(optimizations)
       
       # Publish reflection insights for Daimon awareness
       self._publish_workflow_reflection_insights(
           workflow_id=workflow_id,
           daimon_id=daimon_id,
           insights=reflection_insights,
           optimizations=optimizations
       )
   ```

3. **Create continuous learning from workflow patterns**:
   ```python
   def _learn_from_workflow_patterns(self):
       """Continuously learn model optimization patterns from completed workflows"""
       # Analyze recent workflow completions
       recent_workflows = self._get_recent_completed_workflows(limit=100)
       
       # Group by workflow type and daimon
       workflow_patterns = self._group_workflows_by_type_and_daimon(recent_workflows)
       
       # For each pattern, find optimal model sequences
       for pattern_key, workflows in workflow_patterns.items():
           optimal_sequence = self._find_optimal_model_sequence_for_pattern(
               workflow_type=pattern_key.workflow_type,
               daimon_id=pattern_key.daimon_id,
               workflows=workflows
           )
       
           # Update model recommendations for this pattern
           self._update_pattern_based_recommendations(
               workflow_type=pattern_key.workflow_type,
               daimon_id=pattern_key.daimon_id,
               optimal_sequence=optimal_sequence
           )
   ```

### Phase 3: Standard Workflow Integration Points
**Goal**: Integrate reflection loops at key points in standard workflow execution.

#### Integration with Helos Workflow Execution:

1. **Command Processing Layer**:
   - When a command is created, initialize workflow tracking context
   - Track which models are recommended for the command

2. **Job Execution Layer**:
   - Before job execution: Record which model will be used
   - After job execution: Automatically capture performance metrics
   - Link job outcomes to model performance

3. **Daimon Tool Execution Layer**:
   - Wrap all Daimon tool execution with usage tracking
   - Automatically record tool-specific model performance
   - Link tool success/failure to model choice

4. **Event Stream Processing Layer**:
   - Use event subscriptions to trigger reflection at key points
   - Publish model usage events for real-time monitoring
   - Chain reflection events to optimization events

### Phase 4: Transparent Optimization Feedback Loops
**Goal**: Create feedback loops that automatically optimize model selection based on workflow reflection.

#### Changes:

1. **Automatic Model Performance Updates**:
   ```python
   def _update_model_from_workflow_reflection(self, workflow_reflection: Dict):
       """Automatically update model performance based on workflow reflection"""
       for model_usage in workflow_reflection.get("model_usage", []):
           model_endpoint = self._reconstruct_model_endpoint(model_usage)
           
           # Update model metrics based on workflow context
           workflow_success = workflow_reflection.get("workflow_success", False)
           workflow_efficiency = workflow_reflection.get("efficiency_score", 0.5)
           
           # Adjust model performance based on workflow outcome
           adjusted_success = model_usage["success_rate"] * (0.5 + workflow_efficiency * 0.5)
           adjusted_latency = model_usage["latency_ms"] * (2.0 - workflow_efficiency)
           
           # Apply updates with workflow-specific weighting
           self._update_model_metrics(
               model_endpoint=model_endpoint,
               success_rate=adjusted_success,
               latency_ms=adjusted_latency,
               workflow_weight=workflow_reflection.get("workflow_importance", 1.0)
           )
   ```

2. **Workflow-Based Model Recommendation Adjustment**:
   ```python
   def _adjust_recommendations_for_workflow_patterns(self, 
                                                   base_recommendation: ModelEndpoint,
                                                   workflow_context: Dict) -> ModelEndpoint:
       """Adjust model recommendations based on learned workflow patterns"""
       workflow_type = workflow_context.get("workflow_type")
       daimon_id = workflow_context.get("daimon_id")
       workflow_complexity = workflow_context.get("complexity")
       
       # Check if we have learned optimizations for this workflow pattern
       pattern_key = (workflow_type, daimon_id, workflow_complexity)
       learned_optimization = self._get_learned_workflow_optimization(pattern_key)
       
       if learned_optimization and learned_optimization.confidence > 0.7:
           # Use the learned optimization
           return learned_optimization.recommended_model
       
       # Fall back to base recommendation with workflow awareness
       return self._apply_workflow_awareness(
           base_recommendation=base_recommendation,
           workflow_context=workflow_context
       )
   ```

3. **Real-time Optimization Triggering**:
   ```python
   def _check_for_workflow_based_optimization(self, workflow_context: Dict):
       """Check if we should trigger optimization based on workflow context"""
       # Track recent performance for this workflow pattern
       workflow_key = self._get_workflow_pattern_key(workflow_context)
       
       recent_performance = self._get_recent_workflow_performance(workflow_key)
       
       if len(recent_performance) >= self._min_samples_for_optimization:
           # Check if performance has degraded
           if self._detect_workflow_performance_degradation(recent_performance):
               # Suggest workflow-specific optimization
               optimization_suggestion = self._generate_workflow_optimization_suggestion(
                   workflow_key, recent_performance
               )
               
               if optimization_suggestion.should_trigger_auto_optimize:
                   self._trigger_workflow_model_optimization(workflow_key, optimization_suggestion)
   ```

## Implementation Details

### Workflow Context Tracking:
```python
def _get_current_workflow_context(self) -> Dict[str, Any]:
    """Get the current workflow context for usage tracking"""
    # Check if we're in a workflow execution context
    workflow_id = getattr(self._local_context, "current_workflow_id", None)
    daimon_id = getattr(self._local_context, "current_daimon_id", None)
    job_id = getattr(self._local_context, "current_job_id", None)
    
    return {
        "workflow_id": workflow_id,
        "daimon_id": daimon_id,
        "job_id": job_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "workflow_type": self._infer_workflow_type_from_context(),
        "step_in_workflow": self._get_current_step_in_workflow()
    }
```

### Automatic Event Publishing for Reflection:
```python
def _publish_model_usage_event(self, model_endpoint: ModelEndpoint,
                             usage_data: Dict[str, Any]):
    """Publish model usage event for workflow reflection"""
    self._event_stream.emit(
        type="model.usage.automatic",
        source="model_manager",
        target="*",
        payload={
            "model_endpoint": {
                "provider": model_endpoint.provider.value,
                "model_id": model_endpoint.model_id,
                "is_free": model_endpoint.is_free
            },
            "usage_data": usage_data,
            "workflow_context": self._get_current_workflow_context()
        }
    )
```

### Workflow Completion Detection:
```python
def _setup_workflow_completion_detection(self):
    """Setup automatic detection of workflow completion for reflection"""
    # Subscribe to workflow completion events
    self._event_stream.subscribe(
        EventType.JOB_COMPLETED.value,
        self._check_if_workflow_complete
    )
    
    self._event_stream.subscribe(
        "workflow.explicit.completion",
        self._handle_workflow_completed
    )
    
    # Also check for timeout-based workflow completion
    self._event_stream.subscribe(
        "workflow.timeout",
        self._handle_workflow_timeout_completion
    )
```

## Integration with Standard Daimon Workflows

### How This Works in Practice:

1. **User Issues Command**: 
   - `helos model recommend "analyze this data"`
   - Event Stream creates Command → Job → Events

2. **Model Manager Automatically Engages**:
   - Recommends model based on current knowledge
   - Wraps model client with automatic usage tracking
   - Records workflow context

3. **Daimon Executes Workflow**:
   - Thoth retrieves data using the recommended model
   - All model calls are automatically tracked (latency, tokens, success)
   - No explicit tracking calls needed from Daimon code

4. **Workflow Completes**:
   - Event Stream detects workflow completion
   - Model Manager automatically analyzes all model usage in workflow
   - Generates reflection insights and optimization recommendations
   - Updates model performance metrics based on workflow outcome
   - Publishes insights for Daimon awareness

5. **Learning Accumulates**:
   - Over time, patterns emerge: "For data analysis tasks, Thoth performs 20% better with model X vs Y"
   - These patterns automatically influence future recommendations
   - The system gets smarter without explicit intervention

## Success Metrics for Standard Workflow Reflection

1. **Automation Coverage**:
   - >95% of model usages in standard workflows are automatically tracked
   - Zero manual tracking calls required in Daimon workflow code
   - Consistent tracking across all Daimons and workflow types

2. **Reflection Timeliness**:
   - Model performance insights available within 5 seconds of workflow completion
   - Optimization recommendations generated within 30 seconds
   - Model updates applied before similar workflows are executed

3. **Learning Effectiveness**:
   - 15% improvement in workflow execution time after 50 workflows
   - 10% reduction in token usage for equivalent workflow outcomes
   - 20% increase in workflow success rate through better model selection

4. **System Impact**:
   - Tracking overhead <2% of total workflow execution time
   - No increase in workflow failure rates due to tracking
   - Minimal memory usage for tracking data (<5MB typical)

## Implementation Phases

### Phase 1: Automatic Usage Capture (Weeks 1-2)
- Enhance model client initialization with usage tracking
- Implement workflow context tracking
- Create automatic usage recording middleware
- Unit tests for usage capture

### Phase 2: Workflow-Integrated Reflection (Weeks 3-4)
- Implement workflow completion detection
- Create automatic model reflection triggers
- Build workflow usage analysis algorithms
- Integration testing with Event Stream

### Phase 3: Standard Workflow Integration (Weeks 5-6)
- Hook into Command, Job, and Daimon execution layers
- Implement transparent optimization feedback
- Create publish/subscribe patterns for reflection events
- End-to-end workflow testing

### Phase 4: Optimization Feedback Loops (Weeks 7-8)
- Implement automatic model performance updates
- Create workflow-based recommendation adjustment
- Build real-time optimization triggering
- Chaos testing and validation

## Risk Mitigation

1. **Performance Overhead**:
   - Asynchronous event publishing where possible
   - Efficient data structures for tracking metrics
   - Sampling for high-frequency workflows

2. **Tracking Accuracy**:
   - Multiple methods for estimating token usage
   - Fallback to conservative estimates when uncertain
   - Validation against known benchmarks

3. **Workflow Complexity**:
   - Handle nested workflows and sub-workflows correctly
   - Proper context isolation between concurrent workflows
   - Clear workflow boundary detection

4. **Privacy and Security**:
   - No sensitive data stored in usage tracking
   - Option to disable tracking for sensitive workflows
   - Data retention policies for usage metrics

## Next Steps

1. Review this workflow-focused reflection plan with stakeholders
2. Begin Phase 1 implementation: Automatic usage capture in model client
3. Establish baseline tracking for key workflow types
4. Create feature branch for development
5. Implement core usage tracking and workflow context