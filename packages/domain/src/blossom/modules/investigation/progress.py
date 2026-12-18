from blossom.modules.cases.contract import CaseStatus
from blossom.modules.investigation.contract import PipelineProgress, PipelineStage
from blossom.modules.run_events.contract import RunEvent, RunEventType

INVESTIGATING_STATUSES = frozenset({CaseStatus.READY, CaseStatus.INVESTIGATING})
CLOSED_STATUSES = frozenset({CaseStatus.RESOLVED, CaseStatus.OUT_OF_SCOPE})


def pipeline_progress(status: CaseStatus | None, events: list[RunEvent]) -> PipelineProgress:
    """No case yet means intake still runs the safety filter and the topic sorter.
    The events are those of the latest investigation run of the case."""
    if status is None or status is CaseStatus.SCREENING:
        return PipelineProgress(stage=PipelineStage.SCREENING)
    if status in CLOSED_STATUSES:
        return PipelineProgress(stage=PipelineStage.CLOSED)
    running: list[str] = []
    finished: list[str] = []
    for event in events:
        tool = str(event.payload.get("tool", ""))
        if not tool:
            continue
        if event.type is RunEventType.TOOL_CALLED:
            running.append(tool)
        elif event.type is RunEventType.TOOL_FINISHED:
            if tool in running:
                running.remove(tool)
            if tool not in finished:
                finished.append(tool)
    if status not in INVESTIGATING_STATUSES:
        return PipelineProgress(stage=PipelineStage.WITH_TEAM, finished_tools=finished)
    return PipelineProgress(
        stage=PipelineStage.INVESTIGATING,
        current_tool=running[-1] if running else None,
        finished_tools=finished,
    )
