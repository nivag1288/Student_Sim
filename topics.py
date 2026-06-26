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
    "Structural analysis homework — which method is actually easier, force or displacement",
    "How the geotechnical lab went and whether anyone understood the Atterberg limits test",
    "Internship recruiting for civil engineering firms this semester",
    "Whether to specialize in structural, environmental, transportation, or geotech",
    "The difficulty of fluid mechanics and whether anyone has good resources",
    "Senior capstone project ideas and who has a group yet",
    "The best and worst professors in the CE department",
    "AutoCAD vs. Revit vs. Civil 3D — which one is actually worth learning",
    "How the concrete beam lab turned out and whether anyone's beam survived",
    "PE exam prep — who is planning to sit for it and when",
    "Climate change and how it is changing what civil engineers have to design for",
    "Infrastructure funding and whether the jobs market for CE is actually good",
    "Steel vs. concrete vs. timber — which material everyone secretly prefers",
    "Sustainability and green building requirements in new projects",
    "How hard the soil mechanics midterm was",
    "Co-op vs. traditional internship for CE students",
    "Bridge design competition prep and whether anyone is joining the team",
    "Traffic engineering — does anyone actually find transportation interesting",
    "The ethics of building in flood plains and whether engineers should push back",
    "ASCE student chapter events and whether they are worth going to",
    "How useful statics and dynamics actually feel now vs. freshman year",
    "GIS and remote sensing tools — are they becoming essential for CE",
]
