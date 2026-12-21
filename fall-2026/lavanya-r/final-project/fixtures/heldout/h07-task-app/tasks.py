TASKS = [("write report", False), ("book room", True), ("send invoice", False)]

open_tasks = [t for t, done in TASKS if not done]
print(f"{len(open_tasks)} tasks open")
