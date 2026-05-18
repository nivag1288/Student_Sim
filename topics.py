"""
topics.py — Discussion topic list for the student chat simulation.

A random topic from TOPICS is selected at the start of each simulation run.
The first student to speak will open with a message related to that topic,
and subsequent students will respond naturally in the context of that thread.

To add topics: append strings to TOPICS. Topics work best when they are
specific enough to spark a real conversation but broad enough that any
student personality can weigh in naturally.
"""

TOPICS = [
    "Upcoming midterms — study strategies, what's working, what isn't",
    "Best places to eat on or near campus",
    "What everyone is doing this weekend",
    "A professor who is notoriously tough vs. one who is surprisingly easy",
    "Whether it's worth going out tonight or just staying in",
    "Internship and job recruiting stress this semester",
    "Something funny or weird that happened on campus recently",
    "What everyone is watching, playing, or listening to right now",
    "The hardest or most overwhelming class you're taking this semester",
    "Sleep schedules and caffeine dependence — how bad is everyone doing",
    "Group project horror stories",
    "Campus housing — dorms, apartments, roommate situations",
    "The dining hall: what's actually good and what should be avoided",
    "Spring break or upcoming holiday plans",
    "Money stress — student loans, jobs, budgeting",
    "A recent campus announcement or policy everyone has opinions about",
    "Picking a major, switching majors, or regretting your major",
    "Balancing social life and academics this semester",
    "Best and worst study spots on campus",
    "The most recent sports game, concert, or campus event",
    "Advice for surviving finals season",
    "Things nobody tells you before starting college",
]
