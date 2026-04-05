user_quizzes = {}

def store_quiz(user_id, quiz_data):
    user_quizzes[user_id] = {
        "quiz": quiz_data,
        "current_q": 0,
        "score": 0
    }

def get_current_question(user_id):
    data = user_quizzes.get(user_id)
    if not data:
        return None

    if data["current_q"] < len(data["quiz"]):
        return data["quiz"][data["current_q"]]
    
    return None

def check_answer(user_id, user_answer):
    data = user_quizzes.get(user_id)
    if not data:
        return None

    question = data["quiz"][data["current_q"]]
    correct = question["answer"].lower() == user_answer.lower()

    if correct:
        data["score"] += 1

    data["current_q"] += 1

    return correct

def get_score(user_id):
    data = user_quizzes.get(user_id)
    if not data:
        return 0

    return data["score"], len(data["quiz"])

user_stats = {}

def update_user(user_id, correct):
    if user_id not in user_stats:
        user_stats[user_id] = {
            "correct": 0,
            "wrong": 0,
            "difficulty": "medium"
        }

    if correct:
        user_stats[user_id]["correct"] += 1
    else:
        user_stats[user_id]["wrong"] += 1

    total = user_stats[user_id]["correct"] + user_stats[user_id]["wrong"]

    if total >= 3:
        accuracy = user_stats[user_id]["correct"] / total

        if accuracy > 0.8:
            user_stats[user_id]["difficulty"] = "hard"
        elif accuracy < 0.5:
            user_stats[user_id]["difficulty"] = "easy"
        else:
            user_stats[user_id]["difficulty"] = "medium"


def get_user_difficulty(user_id):
    return user_stats.get(user_id, {}).get("difficulty", "medium")