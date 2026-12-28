from pathlib import Path

root=Path(".")

folders=[
    "app/api",
    "app/services",
    "app/rag",
    "app/core",
    "data",
    "templates",
    "static",
    "uploads",
    "tests",
]

files=[
    "app/main.py",
    "requirements.txt",
    "run.py",
    "ingest_kb.py",
    ".env",
]

for f in folders:
    (root/f).mkdir(parents=True,exist_ok=True)

for file in files:
    (root/file).touch(exist_ok=True)

print("folders and files created successfully")