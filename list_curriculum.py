import os
curriculum_dir = "backend/app/content/curriculum"
files = [f for f in os.listdir(curriculum_dir) if f.endswith(".py")]
for f in sorted(files):
    print(f)