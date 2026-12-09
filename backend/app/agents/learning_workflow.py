
from typing import TypedDict, List, Dict, Any

from langgraph.graph import StateGraph, START, END

from backend.app.models.schemas import QuestionAnswer
from backend.app.services.performance_service import analyze_performance
from backend.app.services.knowledge_base import retrieve_context
from backend.app.agents.curriculum_planner import create_learning_path
from backend.app.agents.assignment_generator import generate_assignment


class LearningState(TypedDict, total=False):
    answers: List[Dict[str, Any]]
    performance_report: Dict[str, Any]
    retrieved_context: Dict[str, Any]
    learning_plan: Dict[str, Any]
    assignment: Dict[str, Any]


def performance_analyzer_node(state: LearningState):
    answers = [QuestionAnswer(**answer) for answer in state["answers"]]
    report = analyze_performance(answers)
    return {"performance_report": report}




def knowledge_retrieval_node(state: LearningState):
    report = state["performance_report"]
    topic_performance = report.get("topic_performance", [])

    topic_materials = {}

    for item in topic_performance:
        topic = item["topic"]

        query = (
            f"Python {topic}: explain the concept, "
            "syntax, examples and common mistakes"
        )

        results = retrieve_context(
            query,
            topic=topic,
            n_results=2
        )

        documents = results.get("documents", [[]])[0]
        topic_materials[topic] = documents

    return {
        "retrieved_context": {
            "topic_materials": topic_materials
        }
    }




def curriculum_planner_node(state: LearningState):
    report = state["performance_report"]
    context = state.get("retrieved_context", {})

    learning_plan = create_learning_path(
    report,
    state.get("retrieved_context", {})
)


    return {"learning_plan": learning_plan}


def assignment_generator_node(state: LearningState):
    learning_path = state["learning_plan"]["learning_path"]
    assignment = generate_assignment(learning_path)
    return {"assignment": assignment}


def build_learning_workflow():
    workflow = StateGraph(LearningState)

    workflow.add_node("performance_analyzer", performance_analyzer_node)
    workflow.add_node("knowledge_retrieval", knowledge_retrieval_node)
    workflow.add_node("curriculum_planner", curriculum_planner_node)
    workflow.add_node("assignment_generator", assignment_generator_node)

    workflow.add_edge(START, "performance_analyzer")
    workflow.add_edge("performance_analyzer", "knowledge_retrieval")
    workflow.add_edge("knowledge_retrieval", "curriculum_planner")
    workflow.add_edge("curriculum_planner", "assignment_generator")
    workflow.add_edge("assignment_generator", END)

    return workflow.compile()


learning_workflow = build_learning_workflow()
