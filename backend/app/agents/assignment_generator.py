
import uuid
import random


QUESTION_BANK = {
    "Variables": {
        "easy": [
            {
                "question": "Which Python function checks the data type of a variable?",
                "options": ["type()", "print()", "input()", "len()"],
                "correct_answer": "type()",
                "explanation": "type() returns the data type of an object."
            }
        ],
        "medium": [
            {
                "question": "What is the output of x = 10; x += 5; print(x)?",
                "options": ["10", "15", "5", "Error"],
                "correct_answer": "15",
                "explanation": "The += operator adds 5 to the existing value."
            }
        ],
        "hard": [
            {
                "question": "What is the output of x = [1, 2]; y = x; y.append(3); print(x)?",
                "options": ["[1, 2]", "[1, 2, 3]", "[3]", "Error"],
                "correct_answer": "[1, 2, 3]",
                "explanation": "Both variables reference the same list object."
            }
        ]
    },

    "Loops": {
        "easy": [
            {
                "question": "Which keyword is used to iterate over a sequence?",
                "options": ["for", "if", "def", "class"],
                "correct_answer": "for",
                "explanation": "A for loop iterates over sequence elements."
            }
        ],
        "medium": [
            {
                "question": "How many times does range(3) execute?",
                "options": ["2", "3", "4", "1"],
                "correct_answer": "3",
                "explanation": "range(3) generates 0, 1 and 2."
            }
        ],
        "hard": [
            {
                "question": "What does this print: for i in range(3): print(i, end=' ')?",
                "options": ["1 2 3", "0 1 2", "0 1 2 3", "3"],
                "correct_answer": "0 1 2",
                "explanation": "range(3) generates 0, 1 and 2."
            }
        ]
    },

    "Functions": {
        "easy": [
            {
                "question": "Which keyword defines a function in Python?",
                "options": ["def", "function", "fun", "define"],
                "correct_answer": "def",
                "explanation": "Python uses def to define functions."
            }
        ],
        "medium": [
            {
                "question": "What does a return statement do?",
                "options": [
                    "Repeats a function",
                    "Returns a value",
                    "Prints automatically",
                    "Stops Python"
                ],
                "correct_answer": "Returns a value",
                "explanation": "return sends a result back to the caller."
            }
        ],
        "hard": [
            {
                "question": "What is the output of def f(x=[]): x.append(1); return x; print(f()); print(f())?",
                "options": ["[1] then [1]", "[1] then [1, 1]", "Error", "[] then [1]"],
                "correct_answer": "[1] then [1, 1]",
                "explanation": "A mutable default argument is shared across calls."
            }
        ]
    },

    "Lists": {
        "easy": [
            {
                "question": "Which method adds an item to the end of a list?",
                "options": ["append()", "remove()", "pop()", "clear()"],
                "correct_answer": "append()",
                "explanation": "append() adds an element to the end."
            }
        ],
        "medium": [
            {
                "question": "What is the output of [1, 2, 3][1]?",
                "options": ["1", "2", "3", "Error"],
                "correct_answer": "2",
                "explanation": "Python list indexing starts at zero."
            }
        ],
        "hard": [
            {
                "question": "What is the output of [x*x for x in range(4) if x % 2 == 0]?",
                "options": ["[0, 1, 4, 9]", "[0, 4]", "[1, 9]", "[2, 4]"],
                "correct_answer": "[0, 4]",
                "explanation": "The comprehension squares only even numbers."
            }
        ]
    },

    "OOP": {
        "easy": [
            {
                "question": "Which keyword creates a class in Python?",
                "options": ["class", "def", "object", "new"],
                "correct_answer": "class",
                "explanation": "The class keyword defines a class."
            }
        ],
        "medium": [
            {
                "question": "What is the purpose of __init__?",
                "options": [
                    "Destroy an object",
                    "Initialize an object",
                    "Import a module",
                    "Create a loop"
                ],
                "correct_answer": "Initialize an object",
                "explanation": "__init__ initializes a newly created instance."
            }
        ],
        "hard": [
            {
                "question": "Which OOP concept allows a child class to reuse parent class methods?",
                "options": ["Encapsulation", "Inheritance", "Polymorphism", "Abstraction"],
                "correct_answer": "Inheritance",
                "explanation": "Inheritance allows a class to derive behavior from another class."
            }
        ]
    }
}


def generate_assignment(learning_path):
    questions = []

    for item in learning_path:
        topic = item["topic"]
        priority = item.get("priority", "Medium")

        if priority == "High":
            difficulty = "easy"
        elif priority == "Low":
            difficulty = "hard"
        else:
            difficulty = "medium"

        topic_questions = QUESTION_BANK.get(topic, {})
        available_questions = topic_questions.get(difficulty, [])

        if not available_questions:
            available_questions = topic_questions.get("medium", [])
            difficulty = "medium"

        if not available_questions:
            continue

        selected = random.choice(available_questions)

        questions.append({
            "question_id": str(uuid.uuid4()),
            "topic": topic,
            "difficulty": difficulty,
            **selected
        })

    return {
        "total_questions": len(questions),
        "questions": questions
    }
