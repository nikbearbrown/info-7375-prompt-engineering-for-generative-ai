with open("words.txt") as f:
    words = f.read().split()

print(f"{len(words)} words")
