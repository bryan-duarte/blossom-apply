"""Review the eval candidates from staff corrections and export the accepted ones."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from uuid import UUID

from blossom.container import Container
from blossom.core.actor import Actor, ActorRole
from blossom.core.errors import Forbidden, Unauthorized
from blossom.evals.dataset import FEEDBACK_FILE
from blossom.modules.eval_feedback.contract import CandidateView, Verdict
from blossom.modules.staff.contract import StaffRole


async def staff_actor(container: Container, staff_id: str) -> Actor:
    staff = await container.staff.find(staff_id)
    if staff is None:
        raise Unauthorized("unknown_actor")
    if staff.role is StaffRole.NO_ACCESS:
        raise Forbidden("no_access")
    return Actor(role=ActorRole(staff.role), id=staff.id)


def candidate_line(candidate: CandidateView) -> str:
    golden = candidate.golden
    description = golden.description if golden else "(no draft yet)"
    return (
        f"{candidate.id}  {candidate.kind:<6} {candidate.status:<14} "
        f"{candidate.reason_code or '-':<22} {description}"
    )


async def list_pending(container: Container) -> list[str]:
    return [candidate_line(candidate) for candidate in await container.eval_feedback.pending()]


async def resolve(container: Container, staff_id: str, candidate_id: UUID, verdict: Verdict) -> str:
    actor = await staff_actor(container, staff_id)
    candidate = await container.eval_feedback.resolve(actor, candidate_id, verdict)
    return candidate_line(candidate)


def exported_case_ids(feedback_file: Path) -> set[str]:
    if not feedback_file.exists():
        return set()
    lines = feedback_file.read_text(encoding="utf-8").splitlines()
    return {json.loads(line)["case_id"] for line in lines if line.strip()}


async def export(container: Container, feedback_file: Path = FEEDBACK_FILE) -> int:
    """Appends each accepted candidate once, also after a crash between the write and the mark."""
    accepted = await container.eval_feedback.accepted_for_export()
    already_in_file = exported_case_ids(feedback_file)
    new_lines = [
        candidate.golden.model_dump_json()
        for candidate in accepted
        if candidate.golden is not None and candidate.golden.case_id not in already_in_file
    ]
    if new_lines:
        with feedback_file.open("a", encoding="utf-8") as feedback:
            feedback.write("".join(f"{line}\n" for line in new_lines))
    await container.eval_feedback.mark_exported([candidate.id for candidate in accepted])
    return len(new_lines)


def add_candidate_commands(commands: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = commands.add_parser("candidates", help="review eval candidates from staff feedback")
    actions = parser.add_subparsers(dest="candidate_action", required=True)
    actions.add_parser("list", help="the candidates that wait for a review")
    for verdict in Verdict:
        verdict_parser = actions.add_parser(verdict.value, help=f"{verdict.value} one candidate")
        verdict_parser.add_argument("candidate_id", type=UUID)
        verdict_parser.add_argument("--as", dest="staff_id", required=True, help="a supervisor id")
    actions.add_parser("export", help=f"append the accepted candidates to {FEEDBACK_FILE.name}")
