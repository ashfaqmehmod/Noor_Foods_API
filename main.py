def welcome(name):
    return f"Welcome to AI Engineering, {name}!"


def show_skills():
    skills = [
        "Python",
        "FastAPI",
        "PostgreSQL",
        "Artificial Intelligence"
    ]

    for skill in skills:
        print(skill)


print(welcome("Ashfaq"))

print("\nMy Learning Roadmap:")

show_skills()