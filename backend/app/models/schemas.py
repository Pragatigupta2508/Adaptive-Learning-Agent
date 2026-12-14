from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from backend.app.core.config import DEFAULT_COURSE_ID


class QuestionAnswer(BaseModel):
    question_id: str
    topic: str
    difficulty: str
    answer: str
    correct_answer: str


class AssessmentSubmission(BaseModel):
    student_id: str = Field(min_length=1)
    student_name: str = Field(min_length=1)
    course_id: str = DEFAULT_COURSE_ID
    answers: List[QuestionAnswer] = Field(min_length=1)


class TopicPerformance(BaseModel):
    topic: str
    score: float
    total_questions: int
    correct_answers: int


class PerformanceReport(BaseModel):
    overall_score: float
    topic_performance: List[TopicPerformance]
    weak_topics: List[str]
    strong_topics: List[str]


class SubmittedAnswer(BaseModel):
    question_id: str
    answer: str


class AssignmentEvaluationRequest(BaseModel):
    answers: List[SubmittedAnswer]
    questions: list


class AssignmentSubmissionRequest(BaseModel):
    assignment_id: str
    answers: List[SubmittedAnswer] = Field(min_length=1)


class RegisterRequest(BaseModel):
    student_id: str = Field(min_length=3, max_length=40)
    name: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=6, max_length=128)


class LoginRequest(BaseModel):
    student_id: str = Field(min_length=1)
    password: str = Field(min_length=1)


class LearningModule(BaseModel):
    """One module (topic) of a learning path.

    learning_objective and objective_source are optional so plans saved
    before objectives existed still validate. Extra keys are kept.
    """
    model_config = ConfigDict(extra="allow")

    topic: str = Field(min_length=1)
    score: float
    priority: Literal["High", "Medium", "Low"]
    recommended_difficulty: Literal["easy", "medium", "hard"]
    recommended_action: str
    study_material: List[str] = Field(default_factory=list)
    learning_objective: Optional[str] = None
    # "llm": written by the LLM and checked against the notes
    # "course_notes": built by rules from the course notes
    # "unavailable": not enough course material to state an objective
    objective_source: Optional[Literal["llm", "course_notes", "unavailable"]] = None


class LearningPlan(BaseModel):
    model_config = ConfigDict(extra="allow")

    learning_path: List[LearningModule]
    coach_summary: Optional[str] = None
    generated_by: Literal["llm", "rules"] = "rules"
    llm_model: Optional[str] = None
    message: str = ""
