from blender_modeling_coach import LESSONS, inspect_faces

for part, values in LESSONS.items():
    print(f"{part}: {' -> '.join(step.title for step in values['en'].steps)}")
print(inspect_faces([(0, 1, 2, 3), (1, 4, 5, 2)]))
