
from datetime import datetime, timezone
from typing import List
from bson import ObjectId
from fastapi import APIRouter
from pydantic import BaseModel

from backend.app.models.schemas import AssessmentSubmission
from backend.app.services.performance_service import analyze_performance
from backend.app.agents.adaptive_engine import adapt_learning_path
from backend.app.agents.curriculum_planner import create_learning_path
from backend.app.agents.assignment_generator import generate_assignment
from backend.app.agents.evaluation_agent import evaluate_assignment
from backend.app.agents.adaptive_engine import adapt_learning_path

from backend.app.database.mongodb import (
    students_collection,
    assessment_collection,
    progress_collection,
    assignments_collection
)

router = APIRouter()


class SubmittedAnswer(BaseModel):
    question_id: str
    answer: str


class AssignmentEvaluationRequest(BaseModel):
    answers: List[SubmittedAnswer]
    questions: list

class AssignmentSubmissionRequest(BaseModel):
    assignment_id: str
    answers: List[SubmittedAnswer]
    
@router.post("/assessment/submit")
def submit_assessment(submission: AssessmentSubmission):
    report = analyze_performance(submission.answers)

    student = students_collection.find_one(
        {"student_id": submission.student_id}
    )

    if not student:
        students_collection.insert_one({
            "student_id": submission.student_id,
            "name": submission.student_name,
            "subject": "Python Programming",
            "created_at": datetime.now(timezone.utc)
        })

    assessment_record = {
        "student_id": submission.student_id,
        "student_name": submission.student_name,
        "performance": report,
        "submitted_at": datetime.now(timezone.utc)
    }

    assessment_collection.insert_one(assessment_record)

    progress_collection.update_one(
        {"student_id": submission.student_id},
        {
            "$set": {
                "latest_performance": report,
                "updated_at": datetime.now(timezone.utc)
            },
            "$setOnInsert": {
                "student_id": submission.student_id
            },
            "$inc": {"assessment_count": 1}
        },
        upsert=True
    )

    return {
        "student_id": submission.student_id,
        "student_name": submission.student_name,
        "message": "Assessment saved successfully",
        **report
    }


@router.post("/learning/generate")
def generate_learning(submission: AssessmentSubmission):
    report = analyze_performance(submission.answers)

    learning_plan = create_learning_path(report)

    assignment = generate_assignment(
        learning_plan["learning_path"]
    )

    return {
        "student_id": submission.student_id,
        "student_name": submission.student_name,
        "performance": report,
        "learning_plan": learning_plan,
        "assignment": assignment
    }


@router.post("/assignment/evaluate")
def evaluate_student_assignment(
    request: AssignmentEvaluationRequest
):
    submitted_answers = [
        answer.model_dump()
        for answer in request.answers
    ]

    result = evaluate_assignment(
        submitted_answers,
        request.questions
    )

    return result


@router.post("/learning/adapt")
def adapt_curriculum(request: AssignmentEvaluationRequest):
    submitted_answers = [
        answer.model_dump()
        for answer in request.answers
    ]

    evaluation = evaluate_assignment(
        submitted_answers,
        request.questions
    )

    adaptive_plan = adapt_learning_path(evaluation)

    return {
        "evaluation": evaluation,
        "adaptive_plan": adaptive_plan
    }
@router.get("/students/{student_id}/history")
def get_student_history(student_id: str):

    student = students_collection.find_one(
        {"student_id": student_id},
        {"_id": 0}
    )

    if not student:
        return {"message": "Student not found"}

    assessments = list(
        assessment_collection.find(
            {"student_id": student_id},
            {"_id": 0}
        ).sort("submitted_at", -1)
    )

    progress = progress_collection.find_one(
        {"student_id": student_id},
        {"_id": 0}
    )

    return {
        "student": student,
        "assessment_count": len(assessments),
        "assessment_history": assessments,
        "current_progress": progress
    }
from backend.app.agents.learning_workflow import learning_workflow



@router.post("/agents/run")
def run_learning_agents(submission: AssessmentSubmission):

    answers = [
        answer.model_dump()
        for answer in submission.answers
    ]

    result = learning_workflow.invoke({
        "answers": answers
    })

    now = datetime.now(timezone.utc)

    performance = result["performance_report"]

    # Create student record if it doesn't exist
    students_collection.update_one(
        {"student_id": submission.student_id},
        {
            "$set": {
                "name": submission.student_name,
                "subject": "Python Programming"
            },
            "$setOnInsert": {
                "created_at": now
            }
        },
        upsert=True
    )

    # Save assessment history
    assessment_collection.insert_one({
        "student_id": submission.student_id,
        "student_name": submission.student_name,
        "performance": performance,
        "submitted_at": now
    })

    # Update persistent learning progress
    progress_collection.update_one(
        {"student_id": submission.student_id},
        {
            "$set": {
                "latest_performance": performance,
                "updated_at": now
            },
            "$inc": {
                "assessment_count": 1
            },
            "$setOnInsert": {
                "student_id": submission.student_id
            }
        },
        upsert=True
    )

    # Save personalized assignment
    assignment_record = {
        "student_id": submission.student_id,
        "student_name": submission.student_name,
        "performance": performance,
        "learning_plan": result["learning_plan"],
        "assignment": result["assignment"],
        "status": "generated",
        "generated_at": now
    }

    saved_assignment = assignments_collection.insert_one(
        assignment_record
    )

    return {
        "student_id": submission.student_id,
        "student_name": submission.student_name,
        "assignment_id": str(saved_assignment.inserted_id),
        "performance": performance,
        "learning_plan": result["learning_plan"],
        "assignment": result["assignment"],
        "message": "Personalized assignment generated and saved successfully"
    }

@router.post("/assignment/submit")
def submit_assignment(request: AssignmentSubmissionRequest):

    if not ObjectId.is_valid(request.assignment_id):
        return {"message": "Invalid assignment ID"}

    assignment_record = assignments_collection.find_one({
        "_id": ObjectId(request.assignment_id)
    })

    if not assignment_record:
        return {"message": "Assignment not found"}

    submitted_answers = [
        answer.model_dump()
        for answer in request.answers
    ]

    questions = assignment_record["assignment"]["questions"]

    evaluation = evaluate_assignment(
        submitted_answers,
        questions
    )

    assessment_collection.insert_one({
        "student_id": assignment_record["student_id"],
        "student_name": assignment_record.get("student_name", "Student"),
        "assignment_id": request.assignment_id,
        "evaluation": evaluation,
        "submitted_at": datetime.now(timezone.utc)
    })

    assignments_collection.update_one(
        {"_id": ObjectId(request.assignment_id)},
        {"$set": {"status": "evaluated"}}
    )

    return {
        "message": "Assignment evaluated successfully",
        "evaluation": evaluation
    }
@router.post("/assignment/adapt/{assignment_id}")
def adapt_after_assignment(assignment_id: str):

    if not ObjectId.is_valid(assignment_id):
        return {"message": "Invalid assignment ID"}

    assignment_record = assignments_collection.find_one({
        "_id": ObjectId(assignment_id)
    })

    if not assignment_record:
        return {"message": "Assignment not found"}

    evaluation_record = assessment_collection.find_one(
        {
            "assignment_id": assignment_id
        },
        sort=[("submitted_at", -1)]
    )

    if not evaluation_record:
        return {"message": "No evaluation found for this assignment"}

    evaluation = evaluation_record["evaluation"]

    adaptive_plan = adapt_learning_path(evaluation)

    progress_collection.update_one(
        {"student_id": assignment_record["student_id"]},
        {
            "$set": {
                "latest_evaluation": evaluation,
                "updated_learning_path": adaptive_plan,
                "updated_at": datetime.now(timezone.utc)
            }
        },
        upsert=True
    )

    assignments_collection.update_one(
        {"_id": ObjectId(assignment_id)},
        {"$set": {"status": "adapted"}}
    )

    return {
        "message": "Learning curriculum adapted successfully",
        "evaluation": evaluation,
        "adaptive_plan": adaptive_plan
    }

@router.post("/students/{student_id}/next-assignment")
def generate_next_assignment(student_id: str):

    progress = progress_collection.find_one(
        {"student_id": student_id}
    )

    if not progress or not progress.get("updated_learning_path"):
        return {"message": "No adaptive learning path found"}

    adaptive_path = progress["updated_learning_path"]["updated_learning_path"]

    assignment = generate_assignment(adaptive_path)

    record = {
        "student_id": student_id,
        "learning_plan": progress["updated_learning_path"],
        "assignment": assignment,
        "status": "generated",
        "generated_at": datetime.now(timezone.utc)
    }

    saved = assignments_collection.insert_one(record)

    return {
        "message": "Next personalized assignment generated",
        "assignment_id": str(saved.inserted_id),
        "assignment": assignment
    }
