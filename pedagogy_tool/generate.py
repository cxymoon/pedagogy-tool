"""Real API generators and a separate, explicitly synthetic offline smoke fixture."""
from dataclasses import asdict
from datetime import datetime, timezone
import copy
import os
import random
from .records import SCHEMA, digest, normalize, validate
from .core.config import ModelConfig, MCTSConfig
from .core.llm_client import LLMClient, Generation
from .core.mcts import EduMCTS
from . import master_prompts as prompts


def node_id(node):
    parts = []
    while node.parent is not None:
        parts.append(node.action_from_parent)
        node = node.parent
    return "root" + "".join("/" + a for a in reversed(parts))


def snapshot(root):
    result, stack = [], [root]
    while stack:
        n = stack.pop()
        result.append({"node_id": node_id(n), "parent_id": node_id(n.parent) if n.parent else None,
                       "action": n.action_from_parent, "history": copy.deepcopy(n.conversation_history),
                       "step_count": n.step_count, "visit_count": n.visit_count, "q_value": n.q_value,
                       "transition_progress": n.transition_progress, "transition_eval": n.transition_eval,
                       "is_terminal": n.is_terminal, "is_correct": n.is_correct})
        stack.extend(reversed(list(n.children.values())))
    return result


class RecordedSearch(EduMCTS):
    def __init__(self, llm, cfg):
        super().__init__(llm, cfg)
        self.root, self.events = None, []

    def _initialize_root(self, *args):
        self.root, info = super()._initialize_root(*args)
        return self.root, info

    def _expand(self, node, *args):
        child = super()._expand(node, *args)
        self.events.append({"kind": "transition", "node_id": node_id(child), "parent_id": node_id(node),
                            "action": child.action_from_parent, "evaluation": child.transition_eval})
        return child

    def search(self, *args):
        def callback(index, reward, node, correct_count, **values):
            self.events.append({"kind": "backup", "rollout": index, "node_id": node_id(node),
                                "reward": reward, "correct_count": correct_count, **values})
        return super().search(*args, rollout_callback=callback)


def client_from_env(model=None):
    key, name = os.environ.get("PEDAGOGY_API_KEY", ""), model or os.environ.get("PEDAGOGY_MODEL", "")
    if not key or not name:
        raise ValueError("Set PEDAGOGY_API_KEY and PEDAGOGY_MODEL (or --model). Offline replay needs neither.")
    cfg = ModelConfig(api_key=key, model_name=name,
                      base_url=os.environ.get("PEDAGOGY_BASE_URL", "https://api.openai.com/v1"))
    return LLMClient(cfg)


def generate_edu(sample, llm, rollouts=20, depth=10, seed=42):
    random.seed(seed)
    cfg = MCTSConfig(num_rollouts=rollouts, max_depth=depth)
    engine = RecordedSearch(llm, cfg)
    result = engine.search(sample.get("problem", sample.get("input", "")),
                           sample.get("reference", sample.get("output", "")))
    if not result.get("best_trajectory"):
        # A failed search remains inspectable. It must not masquerade as retained SFT.
        result["best_trajectory"] = engine.root.conversation_history
    record = normalize(result)
    record["tree"], record["events"] = snapshot(engine.root), engine.events
    record["provenance"] = {"origin": "new API generation", "created_utc": datetime.now(timezone.utc).isoformat(),
                            "seed": seed, "model": llm.cfg.model_name, "search_config": asdict(cfg),
                            "retained": result["best_reward"] > 0}
    validate(record)
    return record


def generate_master(sample, llm, scene="error_correction", analogy=None):
    problem = sample.get("problem", sample.get("input", ""))
    reference = sample.get("reference", sample.get("output", ""))
    turns = []

    def call(role, label, system, user, temperature):
        response = llm._chat(system, user, temperature=temperature, max_tokens=1600)
        turns.append({"role": role, "label": label, "content": response.text, "truncated": response.truncated})
        return response.text

    if scene == "error_correction":
        first = call("student", "Dull Student", prompts.DULL_STUDENT_SYSTEM, f"Question: {problem}", .8)
        guide = call("teacher_guidance", "Teacher Guidance", prompts.TEACHER_EC_SYSTEM,
                     f"Question: {problem}\n\nStandard Answer: {reference}\n\nStudent's Answer: {first}\n\nGuide the student without giving the answer.", .2)
        call("student", "Smart Student - Corrected", prompts.SMART_STUDENT_SYSTEM,
             f"Question: {problem}\n\nYour previous answer: {first}\n\nTeacher's guidance: {guide}\n\nStandard Answer: {reference}\n\nCorrect your reasoning and provide the complete solution.", .2)
    elif scene == "debate":
        system = prompts._student_ab_system
        a = call("student", "Student A", system("A"), f"Question: {problem}", .6)
        b = call("student", "Student B", system("B"), f"Question: {problem}\n\nStudent A's answer: {a}\n\nGive your thoughts and comment on Student A.", .6)
        call("student", "Student C - Final", prompts.STUDENT_C_SYSTEM,
             f"Question: {problem}\n\nStandard Answer: {reference}\n\nStudent A: {a}\n\nStudent B: {b}\n\nProvide a complete final synthesis.", .2)
    elif scene == "analogical":
        if not analogy:
            raise ValueError("Analogical generation requires --analogy with a distinct supplied problem.")
        q = analogy.get("problem", analogy.get("input", ""))
        if q.strip() == problem.strip():
            raise ValueError("The analogy must differ from the seed problem.")
        for i, (question, gold) in enumerate([(problem, reference), (q, analogy.get("reference", analogy.get("output", "")))], 1):
            guide = call("teacher_guidance", f"Teacher · Round {i}", prompts.ANALOGY_TEACHER_SYSTEM, f"Question: {question}", .2)
            call("student", f"Student · Round {i}", prompts.ANALOGY_STUDENT_SYSTEM,
                 f"Teacher's explanation: {guide}\n\nQuestion: {question}\n\nStandard Answer: {gold}\n\nSolve step by step.", .2)
        problem += "\n\n[Analogical Problem]\n" + q
    else:
        raise ValueError("Unknown MASTER scene")
    return dict(schema=SCHEMA, id=digest(problem)[:16], method="master", problem=problem, reference=reference,
                turns=turns, tree=[], events=[], search={}, scene=scene,
                provenance={"origin": "new API generation", "implementation": "adapted local MASTER reproduction",
                            "model": llm.cfg.model_name, "reference_visible_to_final_student": True,
                            "max_tokens_per_call": 1600, "global_output_truncation": False,
                            "note": "Protocol adaptation, not a bitwise reproduction of archived 800-token calls."})


class SmokeLLM:
    """Toy messages for checking MCTS wiring; never included in the curated gallery."""
    cfg = ModelConfig(model_name="synthetic-smoke-fixture")
    call_count = 0

    def student_step(self, problem, history):
        self.call_count += 1
        return Generation("Let the unknown be x. We need to solve x + 2 = 5." if not history else "Subtract 2 from each side, so x = 3.", "stop")

    def teacher_act(self, problem, history, action):
        self.call_count += 1
        return Generation("Which inverse operation isolates x?", "stop")

    def evaluate_progress(self, *args, **kwargs):
        self.call_count += 1
        return {"progress": 1, "normalized_progress": .5, "reason": "Synthetic wiring fixture.", "parse_error": False}

    def student_rollout(self, *args, **kwargs):
        self.call_count += 1
        return Generation("Subtracting 2 gives x = 3. Check: 3 + 2 = 5. FINAL ANSWER: 3", "stop")

    def check_solution(self, *args, **kwargs):
        self.call_count += 1
        return {"correct": True, "reason": "Synthetic wiring fixture; no model judgment."}
