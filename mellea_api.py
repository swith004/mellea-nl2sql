import mellea
from pydantic import BaseModel

# Start a Mellea session (connects to local Ollama automatically)
m = mellea.start_session()


# Define a strict output schema for grading answers
class GradeResult(BaseModel):
    is_correct: bool
    feedback: str


# Generative function to evaluate a user's answer against the database result
@mellea.generative
def evaluate_answer(question: str, expected_db_result: str, user_answer: str) -> GradeResult:
    """Compare the user's answer against the actual database result for the given question.
    Mark is_correct as True if the meaning and values match, even if phrased differently."""
    ...


def check_user_answer(question: str, expected_db_result: str, user_answer: str) -> dict:
    """Helper function to run the Mellea evaluation and return a clean dictionary for Flask."""
    result = evaluate_answer(
        m,
        question=question,
        expected_db_result=str(expected_db_result),
        user_answer=user_answer
    )
    return {
        "is_correct": result.is_correct,
        "feedback": result.feedback
    }
  

