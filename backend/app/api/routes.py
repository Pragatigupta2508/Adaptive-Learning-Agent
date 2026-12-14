import hashlib
import hmac
import os
from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, HTTPException
from pymongo.errors import DuplicateKeyError

from backend.app.core.config import COURSE_CATALOG, DEFAULT_COURSE_ID
from backend.app.models.schemas import (
    AssessmentSubmission,
    AssignmentEvaluationRequest,
    AssignmentSubmissionRequest,
    LoginRequest,
    RegisterRequest,
)
from backend.app.services.performance_service import analyze_performance
from backend.app.agents.adaptive_engine import adapt_learning_path
from backend.app.agents.curriculum_planner import create_learning_path
from backend.app.agents.assignment_generator import (
    build_diagnostic,
    diagnostic_answer_key,
    generate_assignment,
)
from backend.app.agents.evaluation_agent import evaluate_assignment
from backend.app.agents.learning_workflow import learning_workflow
from backend.app.database.mongodb import (
    students_collection,
    assessment_collection,
    progress_collection,
    assignments_collection
)

router = APIRouter()

PASSWORD_ITERATIONS = 200_000


# ------------------------------------------------------------------ helpers

def _now():
    return datetime.now(timezone.utc)


def _require_course(course_id):
    if course_id not in COURSE_CATALOG:
        raise HTTPException(status_code=404, detail=f"Unknown course: {course_id}")
    return COURSE_CATALOG[course_id]


def _course_filter(student_id, course_id):
    """Match a student's records for one course.

    Records written before multi-course support have no course_id; they
    belong to the original Python course.
    """
    if course_id == DEFAULT_COURSE_ID:
        return {
            "student_id": student_id,
            "$or": [{"course_id": course_id}, {"course_id": {"$exists": False}}]
        }
    return {"student_id": student_id, "course_id": course_id}


def _parse_object_id(value, label="assignment"):
    if not ObjectId.is_valid(value):
        raise HTTPException(status_code=400, detail=f"Invalid {label} ID")
    return ObjectId(value)


def _hash_password(password, salt=None):
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS)
    return salt.hex(), digest.hex()


def _verify_password(password, salt_hex, hash_hex):
    _, candidate = _hash_password(password, bytes.fromhex(salt_hex))
    return hmac.compare_digest(candidate, hash_hex)


def _public_student(student):
    return {
        "student_id": student["student_id"],
        "name": student.get("name", "Student"),
        "courses": student.get("courses", []),
        "created_at": student.get("created_at"),
    }


def _record_assessment(student_id, student_name, course_id, performance, now, learning_plan=None):
    """Persist a placement result: student enrolment, history entry and progress."""
    students_collection.update_one(
        {"student_id": student_id},
        {
            "$set": {"name": student_name},
            "$addToSet": {"courses": course_id},
            "$setOnInsert": {"created_at": now}
        },
        upsert=True
    )

    assessment_collection.insert_one({
        "student_id": student_id,
        "student_name": student_name,
        "course_id": course_id,
        "type": "diagnostic",
        "performance": performance,
        "submitted_at": now
    })

    progress_update = {
        "course_id": course_id,
        "latest_performance": performance,
        "updated_at": now
    }

    if learning_plan is not None:
        progress_update["learning_plan"] = learning_plan
        progress_update["updated_learning_path"] = None

    progress_collection.update_one(
        _course_filter(student_id, course_id),
        {
            "$set": progress_update,
            "$setOnInsert": {"student_id": student_id},
            "$inc": {"assessment_count": 1}
        },
        upsert=True
    )


def _strip_answers(questions):
    hidden = {"correct_answer", "explanation"}
    return [{k: v for k, v in q.items() if k not in hidden} for q in questions]


# -------------------------------------------------------------- auth/catalog

@router.post("/auth/register")
def register_student(request: RegisterRequest):
    student_id = request.student_id.strip().upper()
    existing = students_collection.find_one({"student_id": student_id})

    if existing and existing.get("password_hash"):
        raise HTTPException(status_code=409, detail="That student ID is already registered. Sign in instead.")

    salt, password_hash = _hash_password(request.password)

    try:
        students_collection.update_one(
            {"student_id": student_id},
            {
                "$set": {
                    "name": request.name.strip(),
                    "password_salt": salt,
                    "password_hash": password_hash
                },
                "$setOnInsert": {"created_at": _now(), "courses": []}
            },
            upsert=True
        )
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="That student ID is already registered.")

    student = students_collection.find_one({"student_id": student_id})
    return {"message": "Account created", "student": _public_student(student)}


@router.post("/auth/login")
def login_student(request: LoginRequest):
    student_id = request.student_id.strip().upper()
    student = students_collection.find_one({"student_id": student_id})

    if not student or not student.get("password_hash"):
        raise HTTPException(status_code=401, detail="No account found for that student ID. Create one to get started.")

    if not _verify_password(request.password, student["password_salt"], student["password_hash"]):
        raise HTTPException(status_code=401, detail="Incorrect password.")

    students_collection.update_one({"student_id": student_id}, {"$set": {"last_login_at": _now()}})
    return {"message": "Signed in", "student": _public_student(student)}


@router.get("/courses")
def list_courses():
    return {"courses": list(COURSE_CATALOG.values())}


@router.get("/courses/{course_id}/diagnostic")
def get_diagnostic(course_id: str):
    course = _require_course(course_id)
    return {
        "course_id": course_id,
        "course_title": course["title"],
        "questions": _strip_answers(build_diagnostic(course_id))
    }


# -------------------------------------------------------- assessment/agents

@router.post("/assessment/submit")
def submit_assessment(submission: AssessmentSubmission):
    _require_course(submission.course_id)
    report = analyze_performance(submission.answers)

    _record_assessment(
        submission.student_id,
        submission.student_name,
        submission.course_id,
        report,
        _now()
    )

    return {
        "student_id": submission.student_id,
        "student_name": submission.student_name,
        "course_id": submission.course_id,
        "message": "Assessment saved successfully",
        **report
    }


@router.post("/learning/generate")
def generate_learning(submission: AssessmentSubmission):
    _require_course(submission.course_id)
    report = analyze_performance(submission.answers)

    learning_plan = create_learning_path(report, course_title=COURSE_CATALOG[submission.course_id]["title"])

    assignment = generate_assignment(
        learning_plan["learning_path"],
        course_id=submission.course_id
    )

    return {
        "student_id": submission.student_id,
        "student_name": submission.student_name,
        "course_id": submission.course_id,
        "performance": report,
        "learning_plan": learning_plan,
        "assignment": assignment
    }


@router.post("/assignment/evaluate")
def evaluate_student_assignment(request: AssignmentEvaluationRequest):
    submitted_answers = [answer.model_dump() for answer in request.answers]
    return evaluate_assignment(submitted_answers, request.questions)


@router.post("/learning/adapt")
def adapt_curriculum(request: AssignmentEvaluationRequest):
    submitted_answers = [answer.model_dump() for answer in request.answers]
    evaluation = evaluate_assignment(submitted_answers, request.questions)

    return {
        "evaluation": evaluation,
        "adaptive_plan": adapt_learning_path(evaluation)
    }


@router.post("/agents/run")
def run_learning_agents(submission: AssessmentSubmission):
    """Run the multi-agent workflow on a placement assessment and save the result."""
    course_id = submission.course_id
    _require_course(course_id)

    # Grade diagnostic questions against the server's answer key rather than
    # trusting the correct answers supplied by the client.
    answer_key = diagnostic_answer_key(course_id)
    answers = []

    for answer in submission.answers:
        record = answer.model_dump()
        record["correct_answer"] = answer_key.get(answer.question_id, answer.correct_answer)
        answers.append(record)

    result = learning_workflow.invoke({
        "course_id": course_id,
        "answers": answers
    })

    now = _now()
    performance = result["performance_report"]

    _record_assessment(
        submission.student_id,
        submission.student_name,
        course_id,
        performance,
        now,
        learning_plan=result["learning_plan"]
    )

    saved_assignment = assignments_collection.insert_one({
        "student_id": submission.student_id,
        "student_name": submission.student_name,
        "course_id": course_id,
        "performance": performance,
        "learning_plan": result["learning_plan"],
        "assignment": result["assignment"],
        "status": "generated",
        "generated_at": now
    })

    return {
        "student_id": submission.student_id,
        "student_name": submission.student_name,
        "course_id": course_id,
        "assignment_id": str(saved_assignment.inserted_id),
        "performance": performance,
        "learning_plan": result["learning_plan"],
        "assignment": result["assignment"],
        "message": "Personalized assignment generated and saved successfully"
    }


# -------------------------------------------------------------- assignments

@router.post("/assignment/submit")
def submit_assignment(request: AssignmentSubmissionRequest):
    assignment_oid = _parse_object_id(request.assignment_id)
    assignment_record = assignments_collection.find_one({"_id": assignment_oid})

    if not assignment_record:
        raise HTTPException(status_code=404, detail="Assignment not found")

    if assignment_record.get("status") != "generated":
        raise HTTPException(status_code=409, detail="This assignment has already been submitted.")

    submitted_answers = [answer.model_dump() for answer in request.answers]
    evaluation = evaluate_assignment(
        submitted_answers,
        assignment_record["assignment"]["questions"]
    )

    assessment_collection.insert_one({
        "student_id": assignment_record["student_id"],
        "student_name": assignment_record.get("student_name", "Student"),
        "course_id": assignment_record.get("course_id", DEFAULT_COURSE_ID),
        "type": "assignment",
        "assignment_id": request.assignment_id,
        "evaluation": evaluation,
        "submitted_at": _now()
    })

    assignments_collection.update_one(
        {"_id": assignment_oid},
        {"$set": {"status": "evaluated", "evaluation": evaluation}}
    )

    return {
        "message": "Assignment evaluated successfully",
        "evaluation": evaluation
    }


@router.post("/assignment/adapt/{assignment_id}")
def adapt_after_assignment(assignment_id: str):
    assignment_oid = _parse_object_id(assignment_id)
    assignment_record = assignments_collection.find_one({"_id": assignment_oid})

    if not assignment_record:
        raise HTTPException(status_code=404, detail="Assignment not found")

    evaluation_record = assessment_collection.find_one(
        {"assignment_id": assignment_id},
        sort=[("submitted_at", -1)]
    )

    if not evaluation_record:
        raise HTTPException(status_code=404, detail="No evaluation found for this assignment")

    evaluation = evaluation_record["evaluation"]
    course_id = assignment_record.get("course_id", DEFAULT_COURSE_ID)

    previous_plan = assignment_record.get("learning_plan") or {}
    previous_path = (
        previous_plan.get("learning_path")
        or previous_plan.get("updated_learning_path")
        or []
    )

    course = COURSE_CATALOG.get(course_id) or COURSE_CATALOG[DEFAULT_COURSE_ID]
    adaptive_plan = adapt_learning_path(evaluation, previous_path, course_title=course["title"])

    progress_collection.update_one(
        _course_filter(assignment_record["student_id"], course_id),
        {
            "$set": {
                "course_id": course_id,
                "latest_evaluation": evaluation,
                "updated_learning_path": adaptive_plan,
                "updated_at": _now()
            },
            "$setOnInsert": {"student_id": assignment_record["student_id"]}
        },
        upsert=True
    )

    assignments_collection.update_one(
        {"_id": assignment_oid},
        {"$set": {"status": "adapted"}}
    )

    return {
        "message": "Learning curriculum adapted successfully",
        "evaluation": evaluation,
        "adaptive_plan": adaptive_plan
    }


@router.post("/students/{student_id}/next-assignment")
def generate_next_assignment(student_id: str, course_id: str = DEFAULT_COURSE_ID):
    _require_course(course_id)
    progress = progress_collection.find_one(_course_filter(student_id, course_id))

    if not progress or not progress.get("updated_learning_path"):
        raise HTTPException(status_code=404, detail="No adaptive learning path found. Submit an assignment first.")

    adaptive_plan = progress["updated_learning_path"]
    adaptive_path = adaptive_plan["updated_learning_path"]

    # Avoid repeating questions from the learner's recent assignments.
    recent = assignments_collection.find(
        _course_filter(student_id, course_id),
        {"assignment.questions.question": 1}
    ).sort("generated_at", -1).limit(5)

    seen_questions = {
        question.get("question")
        for record in recent
        for question in record.get("assignment", {}).get("questions", [])
    }

    assignment = generate_assignment(adaptive_path, course_id=course_id, exclude_questions=seen_questions)
    student = students_collection.find_one({"student_id": student_id}) or {}

    saved = assignments_collection.insert_one({
        "student_id": student_id,
        "student_name": student.get("name", "Student"),
        "course_id": course_id,
        "learning_plan": adaptive_plan,
        "assignment": assignment,
        "status": "generated",
        "generated_at": _now()
    })

    return {
        "message": "Next personalized assignment generated",
        "assignment_id": str(saved.inserted_id),
        "assignment": assignment
    }


# ----------------------------------------------------------------- progress

@router.get("/students/{student_id}/history")
def get_student_history(student_id: str, course_id: str | None = None):
    student = students_collection.find_one(
        {"student_id": student_id},
        {"_id": 0, "password_hash": 0, "password_salt": 0}
    )

    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    query = _course_filter(student_id, course_id) if course_id else {"student_id": student_id}

    assessments = list(
        assessment_collection.find(query, {"_id": 0}).sort("submitted_at", -1)
    )

    progress = progress_collection.find_one(
        _course_filter(student_id, course_id or DEFAULT_COURSE_ID),
        {"_id": 0}
    )

    return {
        "student": student,
        "assessment_count": len(assessments),
        "assessment_history": assessments,
        "current_progress": progress
    }


@router.get("/students/{student_id}/courses")
def get_course_overview(student_id: str):
    """Per-course status for the catalog page: new, in progress, with latest score."""
    overview = {}

    for course_id in COURSE_CATALOG:
        progress = progress_collection.find_one(_course_filter(student_id, course_id), {"_id": 0})

        if not progress:
            overview[course_id] = {"status": "new"}
            continue

        latest_eval = progress.get("latest_evaluation") or {}
        latest_perf = progress.get("latest_performance") or {}

        overview[course_id] = {
            "status": "in_progress",
            "placement_score": latest_perf.get("overall_score"),
            "latest_score": latest_eval.get("score", latest_perf.get("overall_score")),
            "updated_at": progress.get("updated_at"),
        }

    return {"student_id": student_id, "courses": overview}


@router.get("/students/{student_id}/courses/{course_id}/state")
def get_course_state(student_id: str, course_id: str):
    """Everything the workspace needs to resume a course where the learner left off."""
    _require_course(course_id)
    progress = progress_collection.find_one(_course_filter(student_id, course_id), {"_id": 0})

    if not progress or not progress.get("latest_performance"):
        return {"course_id": course_id, "is_new": True}

    latest_assignment = assignments_collection.find_one(
        _course_filter(student_id, course_id),
        sort=[("generated_at", -1)]
    )

    state = {
        "course_id": course_id,
        "is_new": False,
        "performance": progress.get("latest_performance"),
        "learning_plan": progress.get("learning_plan"),
        "adaptive_plan": progress.get("updated_learning_path"),
        "assignment": None,
        "assignment_id": None,
        "evaluation": None,
    }

    if latest_assignment:
        status = latest_assignment.get("status")
        state["assignment_id"] = str(latest_assignment["_id"])
        state["assignment_status"] = status

        if status == "generated":
            state["assignment"] = latest_assignment.get("assignment")
        else:
            state["evaluation"] = latest_assignment.get("evaluation") or progress.get("latest_evaluation")

    return state
