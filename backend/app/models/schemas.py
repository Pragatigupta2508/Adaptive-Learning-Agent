from typing import List

from pydantic import BaseModel, Field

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
