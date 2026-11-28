"""Plan guardrail, kept from agent-pipeline for stages that pick tools.

Keep Plan-Execute where the model chooses tools. Let code build the plan
everywhere else.
"""

from pydantic import BaseModel

TERMINAL_TOOL = "emit_contract"


class PlanStep(BaseModel):
    step_id: int
    intent: str
    tool: str


class Plan(BaseModel):
    steps: list[PlanStep]


class PlanViolation(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code


def validate_plan(plan: Plan, allowed_tools: set[str], max_steps: int) -> None:
    if len(plan.steps) > max_steps:
        raise PlanViolation("PLAN_TOO_LONG", f"{len(plan.steps)} steps, budget {max_steps}")
    for step in plan.steps:
        if step.tool != TERMINAL_TOOL and step.tool not in allowed_tools:
            raise PlanViolation("TOOL_NOT_GRANTED", f"step {step.step_id} calls '{step.tool}'")
    if not plan.steps or plan.steps[-1].tool != TERMINAL_TOOL:
        raise PlanViolation("MISSING_TERMINAL_EMIT", f"plan must end with '{TERMINAL_TOOL}'")
    for step in plan.steps[:-1]:
        if step.tool == TERMINAL_TOOL:
            raise PlanViolation("PREMATURE_EMIT", f"step {step.step_id} emits early")
