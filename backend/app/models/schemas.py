from pydantic import BaseModel, Field
from typing import List, Dict


class QuestionAnswer(BaseModel):
    question_id: str
    topic: str
    difficulty: str
    answer: str
    correct_answer: str


class AssessmentSubmission(BaseModel):
    student_id: str
    student_name: str
    answers: List[QuestionAnswer]


class TopicPerformance(BaseModel):
    topic: str
    score: float
    total_questions: int
    correct_answers: int


class PerformanceReport(BaseModel):
    student_id: str
    overall_score: float
    topic_performance: List[TopicPerformance]
    weak_topics: List[str]
    strong_topics: List[str]