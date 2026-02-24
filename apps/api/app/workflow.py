from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, StateGraph

from .models import MeetingSummary, TranscriptResult


class PipelineState(TypedDict, total=False):
    meeting_id: str
    transcript: TranscriptResult
    summary: MeetingSummary


def build_pipeline(transcribe_fn, summarize_fn):
    graph = StateGraph(PipelineState)

    def transcribe_node(state: PipelineState) -> PipelineState:
        transcript = transcribe_fn(state['meeting_id'])
        return {'meeting_id': state['meeting_id'], 'transcript': transcript}

    def summarize_node(state: PipelineState) -> PipelineState:
        summary = summarize_fn(state['meeting_id'], state['transcript'])
        return {
            'meeting_id': state['meeting_id'],
            'transcript': state['transcript'],
            'summary': summary,
        }

    graph.add_node('transcribe', transcribe_node)
    graph.add_node('summarize', summarize_node)
    graph.set_entry_point('transcribe')
    graph.add_edge('transcribe', 'summarize')
    graph.add_edge('summarize', END)
    return graph.compile()